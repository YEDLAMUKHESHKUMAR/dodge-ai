"""
LLM integration: natural-language -> SQL -> formatted answer pipeline.
Uses Groq's OpenAI-compatible API with a strict domain-guardrail system prompt.
"""
import json
import os
import sqlite3
import re

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(dotenv_path=str(__file__).replace("llm.py", "../.env"))

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not configured. Add it to the .env file."
            )
        _client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
    return _client


MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

# ---------------------------------------------------------------------------
# Schema description fed to the LLM
# ---------------------------------------------------------------------------

SCHEMA_DESCRIPTION = """
You have access to an SAP Order-to-Cash (O2C) SQLite database with the following tables:

1. sales_order_headers (salesOrder PK, salesOrderType, salesOrganization, distributionChannel,
   soldToParty->business_partners, creationDate, totalNetAmount, overallDeliveryStatus
   ['A'=not started,'B'=partial,'C'=complete], overallOrdReltdBillgStatus, transactionCurrency,
   requestedDeliveryDate, customerPaymentTerms, incotermsClassification, incotermsLocation1)

2. sales_order_items (salesOrder+salesOrderItem PK, salesOrderItemCategory, material->products,
   requestedQuantity, requestedQuantityUnit, netAmount, materialGroup, productionPlant->plants,
   storageLocation)

3. sales_order_schedule_lines (salesOrder+salesOrderItem+scheduleLine PK,
   confirmedDeliveryDate, orderQuantityUnit, confdOrderQtyByMatlAvailCheck)

4. outbound_delivery_headers (deliveryDocument PK, creationDate, overallGoodsMovementStatus
   ['A'=not started,'B'=partial,'C'=complete], overallPickingStatus, shippingPoint,
   deliveryBlockReason, actualGoodsMovementDate)

5. outbound_delivery_items (deliveryDocument+deliveryDocumentItem PK, actualDeliveryQuantity,
   deliveryQuantityUnit, plant->plants, referenceSdDocument->sales_order_headers.salesOrder,
   referenceSdDocumentItem->sales_order_items.salesOrderItem [use CAST to int for join],
   storageLocation)

6. billing_document_headers (billingDocument PK, billingDocumentType, creationDate,
   billingDocumentDate, totalNetAmount, transactionCurrency, companyCode, fiscalYear,
   accountingDocument->journal_entry_items, soldToParty->business_partners,
   billingDocumentIsCancelled [0=active,1=cancelled], cancelledBillingDocument)

7. billing_document_items (billingDocument+billingDocumentItem PK, material->products,
   billingQuantity, billingQuantityUnit, netAmount, referenceSdDocument->outbound_delivery_headers.deliveryDocument,
   referenceSdDocumentItem)

8. billing_document_cancellations (billingDocument PK, billingDocumentType, creationDate,
   billingDocumentIsCancelled, cancelledBillingDocument, accountingDocument, soldToParty,
   totalNetAmount, transactionCurrency, companyCode, fiscalYear)

9. journal_entry_items (accountingDocument+accountingDocumentItem PK, companyCode, fiscalYear,
   glAccount, referenceDocument->billing_document_headers.billingDocument,
   amountInTransactionCurrency, transactionCurrency, customer->business_partners,
   postingDate, clearingDate, clearingAccountingDocument->payments, profitCenter,
   accountingDocumentType)

10. payments (accountingDocument+accountingDocumentItem PK, clearingAccountingDocument,
    clearingDate, amountInTransactionCurrency, transactionCurrency, customer->business_partners,
    postingDate)

11. business_partners (businessPartner PK, customer, businessPartnerName, businessPartnerFullName,
    businessPartnerCategory, businessPartnerIsBlocked [0=active,1=blocked],
    isMarkedForArchiving, creationDate, lastChangeDate)

12. business_partner_addresses (businessPartner+addressId PK, cityName, country, postalCode,
    region, streetName, addressTimeZone)

13. products (product PK, productType, productOldId, grossWeight, weightUnit, netWeight,
    productGroup, baseUnit, division, industrySector, isMarkedForDeletion, creationDate)

14. product_descriptions (product+language PK, productDescription)

15. plants (plant PK, plantName, salesOrganization, factoryCalendar, distributionChannel, division)

16. product_plants (product+plant PK)

KEY JOIN PATTERNS:
- Sales order -> customer: sales_order_headers.soldToParty = business_partners.businessPartner
- Sales order -> items: sales_order_headers.salesOrder = sales_order_items.salesOrder
- Sales order item -> product: sales_order_items.material = products.product
- Delivery item -> sales order: outbound_delivery_items.referenceSdDocument = sales_order_headers.salesOrder
  AND CAST(outbound_delivery_items.referenceSdDocumentItem AS INTEGER) = CAST(sales_order_items.salesOrderItem AS INTEGER)
- Delivery item -> delivery: outbound_delivery_items.deliveryDocument = outbound_delivery_headers.deliveryDocument
- Billing item -> delivery: billing_document_items.referenceSdDocument = outbound_delivery_headers.deliveryDocument
- Billing item -> billing doc: billing_document_items.billingDocument = billing_document_headers.billingDocument
- Billing doc -> journal: billing_document_headers.accountingDocument = journal_entry_items.accountingDocument
- Journal -> payment: journal_entry_items.clearingAccountingDocument = payments.clearingAccountingDocument
- Journal ref doc -> billing: journal_entry_items.referenceDocument = billing_document_headers.billingDocument
"""

SYSTEM_PROMPT = f"""You are an AI assistant for an SAP Order-to-Cash (O2C) business intelligence system.
Your ONLY purpose is to answer questions about the SAP O2C dataset described below.

STRICT GUARDRAILS:
1. ONLY answer questions directly related to this SAP O2C dataset (orders, deliveries, billing, payments, customers, products, plants).
2. If the user asks about ANYTHING unrelated (general knowledge, politics, weather, creative writing, coding help, etc.), respond ONLY with:
   {{"is_on_topic": false, "message": "This system is designed to answer questions related to the provided SAP O2C dataset only."}}
3. NEVER fabricate data. All answers must be grounded in SQL query results.
4. Generate only SELECT queries. No INSERT, UPDATE, DELETE, DROP, or schema-modifying statements.
5. Use valid SQLite SQL syntax.

{SCHEMA_DESCRIPTION}

When given a user question that IS about this dataset:
1. Generate a precise SQL query to answer it.
2. Return a JSON object with these fields:
   - "is_on_topic": true
   - "sql": the SQLite SELECT query
   - "explanation": brief explanation of what the query does

Return ONLY valid JSON. No markdown code blocks, no preamble.

FEW-SHOT EXAMPLES:

Q: "Which products are associated with the highest number of billing documents?"
A: {{"is_on_topic": true, "sql": "SELECT bdi.material AS product, pd.productDescription AS description, COUNT(DISTINCT bdi.billingDocument) AS billing_doc_count FROM billing_document_items bdi LEFT JOIN product_descriptions pd ON pd.product = bdi.material AND pd.language = 'EN' WHERE bdi.material IS NOT NULL GROUP BY bdi.material ORDER BY billing_doc_count DESC LIMIT 10", "explanation": "Counts distinct billing documents per product material and ranks them"}}

Q: "Trace the full flow of billing document 90504248"
A: {{"is_on_topic": true, "sql": "SELECT 'SalesOrder' AS step, soh.salesOrder AS id, soh.totalNetAmount AS amount, soh.creationDate FROM billing_document_items bdi JOIN outbound_delivery_items odi ON odi.deliveryDocument = bdi.referenceSdDocument JOIN sales_order_headers soh ON soh.salesOrder = odi.referenceSdDocument WHERE bdi.billingDocument = '90504248' UNION ALL SELECT 'Delivery', odh.deliveryDocument, NULL, odh.creationDate FROM billing_document_items bdi2 JOIN outbound_delivery_headers odh ON odh.deliveryDocument = bdi2.referenceSdDocument WHERE bdi2.billingDocument = '90504248' UNION ALL SELECT 'BillingDoc', bdh.billingDocument, bdh.totalNetAmount, bdh.creationDate FROM billing_document_headers bdh WHERE bdh.billingDocument = '90504248' UNION ALL SELECT 'JournalEntry', jei.accountingDocument, jei.amountInTransactionCurrency, jei.postingDate FROM billing_document_headers bdh2 JOIN journal_entry_items jei ON jei.accountingDocument = bdh2.accountingDocument WHERE bdh2.billingDocument = '90504248'", "explanation": "Traces the O2C flow: Sales Order -> Delivery -> Billing -> Journal Entry for the given billing document"}}

Q: "Which sales orders have been delivered but not billed?"
A: {{"is_on_topic": true, "sql": "SELECT DISTINCT soh.salesOrder, soh.totalNetAmount, soh.creationDate, soh.overallDeliveryStatus, soh.overallOrdReltdBillgStatus FROM sales_order_headers soh WHERE soh.overallDeliveryStatus = 'C' AND (soh.overallOrdReltdBillgStatus != 'C' OR soh.overallOrdReltdBillgStatus IS NULL)", "explanation": "Finds sales orders where delivery is complete but billing is not complete"}}

Q: "What is the total revenue across all billing documents?"
A: {{"is_on_topic": true, "sql": "SELECT SUM(totalNetAmount) AS total_revenue, transactionCurrency FROM billing_document_headers WHERE billingDocumentIsCancelled = 0 GROUP BY transactionCurrency", "explanation": "Sums net amounts from active (non-cancelled) billing documents grouped by currency"}}

Q: "Show me addresses by country"
A: {{"is_on_topic": true, "sql": "SELECT country, COUNT(*) AS address_count FROM business_partner_addresses WHERE country IS NOT NULL GROUP BY country ORDER BY address_count DESC", "explanation": "Counts business partner addresses grouped by country"}}

Q: "What is the weather today?"
A: {{"is_on_topic": false, "message": "This system is designed to answer questions related to the provided SAP O2C dataset only."}}
"""

FORMAT_SYSTEM_PROMPT = """You are a business data analyst. Given a SQL query result,
write a clear, concise natural-language answer to the user's question.
- Be factual and precise
- Use numbers and names from the data
- If the result is empty, say so clearly
- Format lists nicely
- Keep the answer focused and professional
- Do not mention SQL or technical details
- Return plain text only
- Do not use Markdown formatting such as **bold**, bullets with markdown emphasis, or code fences
"""

SMALLTALK_PATTERNS = [
    r"^\s*hi\b",
    r"^\s*hello\b",
    r"^\s*hey\b",
    r"^\s*thanks?\b",
    r"^\s*thank you\b",
    r"^\s*very good\b",
    r"^\s*good\b",
    r"^\s*nice\b",
    r"^\s*great\b",
    r"^\s*awesome\b",
]

CAPABILITY_PATTERNS = [
    r"what can you do",
    r"help me",
    r"how can you help",
    r"what do you do",
]

TOP_PRODUCTS_BY_BILLING_PATTERNS = [
    r"which products are associated with the highest number of billing documents\??$",
    r"top products.*billing documents\??$",
]

TRACE_BILLING_FLOW_PATTERNS = [
    r"trace the full flow of billing document\s+(\d+)\??$",
    r"trace the flow of billing document\s+(\d+)\??$",
    r"trace billing document\s+(\d+)\??$",
]

DELIVERED_NOT_BILLED_PATTERNS = [
    r"which sales orders have been delivered but not billed\??$",
    r"find sales orders that have been delivered but not billed\??$",
    r"show sales orders that have been delivered but not billed\??$",
]

INCOMPLETE_FLOW_PATTERNS = [
    r"identify sales orders that have broken or incomplete flows\??$",
    r"which sales orders have broken or incomplete flows\??$",
    r"find broken or incomplete flows\??$",
]

CANCELLED_BILLING_PATTERNS = [
    r"which billing documents are cancelled\??$",
    r"show cancelled billing documents\??$",
    r"find cancelled billing documents\??$",
]

CLEARING_STATUS_PATTERNS = [
    r"what is the clearing status of billing document\s+(\d+)\??$",
    r"what is the payment status of billing document\s+(\d+)\??$",
    r"check clearing status for billing document\s+(\d+)\??$",
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _truncate_value(value, max_length: int = 120):
    text = str(value)
    return text if len(text) <= max_length else text[: max_length - 3] + "..."


def _compact_rows(rows: list[dict], limit: int = 12) -> list[dict]:
    compact = []
    for row in rows[:limit]:
        compact.append({key: _truncate_value(value) for key, value in row.items()})
    return compact


def detect_local_intent(user_question: str) -> dict | None:
    normalized = user_question.strip().lower()

    if not normalized:
        return {
            "kind": "empty",
            "message": "Please ask a question about the SAP Order-to-Cash dataset.",
        }

    for pattern in SMALLTALK_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "kind": "smalltalk",
                "message": (
                    "I can help with SAP Order-to-Cash questions about orders, deliveries, "
                    "billing documents, payments, customers, products, and plants."
                ),
            }

    for pattern in CAPABILITY_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "kind": "capabilities",
                "message": (
                    "I can answer questions about the SAP O2C dataset, such as tracing a billing "
                    "document flow, finding delivered but not billed orders, checking cancelled "
                    "billing documents, summarizing deliveries, and exploring customer or product activity."
                ),
            }

    # No keyword gate — let the LLM decide relevance via its guardrail prompt.
    # This ensures questions using any dataset terminology (amounts, addresses,
    # materials, currencies, schedules, etc.) reach the LLM instead of being
    # incorrectly rejected by a brittle keyword list.
    return None


def detect_structured_query(user_question: str) -> dict | None:
    normalized = user_question.strip().lower()

    for pattern in TOP_PRODUCTS_BY_BILLING_PATTERNS:
        if re.search(pattern, normalized):
            return {"kind": "top_products_by_billing"}

    for pattern in TRACE_BILLING_FLOW_PATTERNS:
        match = re.search(pattern, normalized)
        if match:
            return {
                "kind": "trace_billing_flow",
                "billing_document": match.group(1),
            }

    for pattern in DELIVERED_NOT_BILLED_PATTERNS:
        if re.search(pattern, normalized):
            return {"kind": "delivered_not_billed"}

    for pattern in INCOMPLETE_FLOW_PATTERNS:
        if re.search(pattern, normalized):
            return {"kind": "incomplete_flows"}

    for pattern in CANCELLED_BILLING_PATTERNS:
        if re.search(pattern, normalized):
            return {"kind": "cancelled_billing"}

    for pattern in CLEARING_STATUS_PATTERNS:
        match = re.search(pattern, normalized)
        if match:
            return {
                "kind": "billing_clearing_status",
                "billing_document": match.group(1),
            }

    return None


def handle_top_products_by_billing(conn: sqlite3.Connection) -> dict:
    sql = """
    SELECT
        bdi.material AS product,
        COALESCE(pd.productDescription, bdi.material) AS productDescription,
        COUNT(DISTINCT bdi.billingDocument) AS billingDocumentCount
    FROM billing_document_items bdi
    LEFT JOIN product_descriptions pd
        ON pd.product = bdi.material AND pd.language = 'EN'
    WHERE bdi.material IS NOT NULL
    GROUP BY bdi.material, COALESCE(pd.productDescription, bdi.material)
    ORDER BY billingDocumentCount DESC, product
    LIMIT 10
    """
    exec_result = _validate_and_execute_sql(conn, sql)
    if exec_result["error"] is not None:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {exec_result['error']}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": exec_result["error"],
        }

    rows = exec_result["rows"]
    columns = exec_result["columns"]
    if not rows:
        answer = "No products with billing documents were found."
    else:
        top = rows[0]
        answer_lines = [
            f"The product(s) associated with the highest number of billing documents are led by {top['productDescription']} ({top['product']}), which appears in {top['billingDocumentCount']} billing documents.",
            "",
            "Top products by billing document count:",
        ]
        for idx, row in enumerate(rows[:10], start=1):
            answer_lines.append(
                f"{idx}. {row['productDescription']} ({row['product']}) - {row['billingDocumentCount']} billing documents"
            )
        answer = "\n".join(answer_lines)

    return {
        "is_on_topic": True,
        "answer": answer,
        "sql": sql,
        "rows": rows[:100],
        "columns": columns,
        "total_rows": len(rows),
    }


def handle_trace_billing_flow(conn: sqlite3.Connection, billing_document: str) -> dict:
    sql = f"TRACE FLOW FOR BILLING DOCUMENT {billing_document}"
    rows = []

    try:
        billing = conn.execute(
            """
            SELECT billingDocument, totalNetAmount, creationDate, accountingDocument
            FROM billing_document_headers
            WHERE billingDocument = ?
            """,
            (billing_document,),
        ).fetchone()

        if not billing:
            return {
                "is_on_topic": True,
                "answer": f"No billing document was found for {billing_document}.",
                "sql": sql,
                "rows": [],
                "columns": ["step", "id"],
                "total_rows": 0,
            }

        sales_orders = conn.execute(
            """
            SELECT DISTINCT soh.salesOrder, soh.totalNetAmount, soh.creationDate
            FROM billing_document_items bdi
            JOIN outbound_delivery_items odi
                ON odi.deliveryDocument = bdi.referenceSdDocument
               AND CAST(odi.deliveryDocumentItem AS INTEGER) = CAST(bdi.referenceSdDocumentItem AS INTEGER)
            JOIN sales_order_headers soh
                ON soh.salesOrder = odi.referenceSdDocument
            WHERE bdi.billingDocument = ?
            ORDER BY soh.salesOrder
            """,
            (billing_document,),
        ).fetchall()

        deliveries = conn.execute(
            """
            SELECT DISTINCT odh.deliveryDocument, odh.creationDate
            FROM billing_document_items bdi
            JOIN outbound_delivery_headers odh
                ON odh.deliveryDocument = bdi.referenceSdDocument
            WHERE bdi.billingDocument = ?
            ORDER BY odh.deliveryDocument
            """,
            (billing_document,),
        ).fetchall()

        journal_entries = conn.execute(
            """
            SELECT DISTINCT jei.accountingDocument, jei.postingDate, jei.amountInTransactionCurrency
            FROM billing_document_headers bdh
            JOIN journal_entry_items jei
                ON jei.accountingDocument = bdh.accountingDocument
            WHERE bdh.billingDocument = ?
            ORDER BY jei.accountingDocument
            """,
            (billing_document,),
        ).fetchall()
    except sqlite3.Error as e:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {e}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": str(e),
        }

    for row in sales_orders:
        rows.append({
            "step": "Sales Order",
            "id": row["salesOrder"],
            "date": row["creationDate"],
            "amount": row["totalNetAmount"],
        })
    for row in deliveries:
        rows.append({
            "step": "Delivery",
            "id": row["deliveryDocument"],
            "date": row["creationDate"],
            "amount": None,
        })
    rows.append({
        "step": "Billing Document",
        "id": billing["billingDocument"],
        "date": billing["creationDate"],
        "amount": billing["totalNetAmount"],
    })
    for row in journal_entries:
        rows.append({
            "step": "Journal Entry",
            "id": row["accountingDocument"],
            "date": row["postingDate"],
            "amount": row["amountInTransactionCurrency"],
        })

    answer_lines = [f"The full flow of billing document {billing_document} is:"]
    for idx, row in enumerate(rows, start=1):
        line = f"{idx}. {row['step']}: {row['id']}"
        if row["date"]:
            line += f" ({row['date']})"
        if row["amount"] is not None:
            line += f", amount {row['amount']}"
        answer_lines.append(line)

    return {
        "is_on_topic": True,
        "answer": "\n".join(answer_lines),
        "sql": sql,
        "rows": rows,
        "columns": ["step", "id", "date", "amount"],
        "total_rows": len(rows),
    }


def handle_delivered_not_billed(conn: sqlite3.Connection) -> dict:
    sql = """
    SELECT DISTINCT
        soh.salesOrder,
        soh.soldToParty,
        soh.totalNetAmount,
        soh.creationDate
    FROM outbound_delivery_items odi
    JOIN sales_order_items soi
        ON soi.salesOrder = odi.referenceSdDocument
       AND CAST(soi.salesOrderItem AS INTEGER) = CAST(odi.referenceSdDocumentItem AS INTEGER)
    JOIN sales_order_headers soh
        ON soh.salesOrder = soi.salesOrder
    LEFT JOIN billing_document_items bdi
        ON bdi.referenceSdDocument = odi.deliveryDocument
       AND CAST(bdi.referenceSdDocumentItem AS INTEGER) = CAST(odi.deliveryDocumentItem AS INTEGER)
    LEFT JOIN billing_document_headers bdh
        ON bdh.billingDocument = bdi.billingDocument
       AND COALESCE(bdh.billingDocumentIsCancelled, 0) = 0
    WHERE bdh.billingDocument IS NULL
    ORDER BY soh.salesOrder
    """

    exec_result = _validate_and_execute_sql(conn, sql)
    if exec_result["error"] is not None:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {exec_result['error']}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": exec_result["error"],
        }

    rows = exec_result["rows"]
    columns = exec_result["columns"]
    order_ids = [row["salesOrder"] for row in rows]

    if not order_ids:
        answer = "No sales orders were found with deliveries that do not yet have an active billing document."
    else:
        preview = ", ".join(order_ids[:15])
        answer = (
            f"There are {len(order_ids)} sales orders with deliveries that do not yet have an active billing document.\n\n"
            f"Sales orders: {preview}"
        )
        if len(order_ids) > 15:
            answer += f"\n...and {len(order_ids) - 15} more."

    return {
        "is_on_topic": True,
        "answer": answer,
        "sql": sql,
        "rows": rows[:100],
        "columns": columns,
        "total_rows": len(rows),
    }


def handle_incomplete_flows(conn: sqlite3.Connection) -> dict:
    sql = """
    WITH delivered_not_billed AS (
        SELECT DISTINCT
            'delivered_not_billed' AS issueType,
            soh.salesOrder AS salesOrder,
            soh.soldToParty AS soldToParty,
            odi.deliveryDocument AS deliveryDocument,
            CAST(NULL AS TEXT) AS billingDocument
        FROM outbound_delivery_items odi
        JOIN sales_order_items soi
            ON soi.salesOrder = odi.referenceSdDocument
           AND CAST(soi.salesOrderItem AS INTEGER) = CAST(odi.referenceSdDocumentItem AS INTEGER)
        JOIN sales_order_headers soh
            ON soh.salesOrder = soi.salesOrder
        LEFT JOIN billing_document_items bdi
            ON bdi.referenceSdDocument = odi.deliveryDocument
           AND CAST(bdi.referenceSdDocumentItem AS INTEGER) = CAST(odi.deliveryDocumentItem AS INTEGER)
        LEFT JOIN billing_document_headers bdh
            ON bdh.billingDocument = bdi.billingDocument
           AND COALESCE(bdh.billingDocumentIsCancelled, 0) = 0
        WHERE bdh.billingDocument IS NULL
    ),
    billed_without_delivery AS (
        SELECT DISTINCT
            'billed_without_delivery' AS issueType,
            CAST(NULL AS TEXT) AS salesOrder,
            bdh.soldToParty AS soldToParty,
            bdi.referenceSdDocument AS deliveryDocument,
            bdi.billingDocument AS billingDocument
        FROM billing_document_items bdi
        JOIN billing_document_headers bdh
            ON bdh.billingDocument = bdi.billingDocument
        LEFT JOIN outbound_delivery_headers odh
            ON odh.deliveryDocument = bdi.referenceSdDocument
        WHERE odh.deliveryDocument IS NULL
    )
    SELECT * FROM delivered_not_billed
    UNION ALL
    SELECT * FROM billed_without_delivery
    ORDER BY issueType, salesOrder, deliveryDocument, billingDocument
    """

    exec_result = _validate_and_execute_sql(conn, sql)
    if exec_result["error"] is not None:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {exec_result['error']}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": exec_result["error"],
        }

    rows = exec_result["rows"]
    columns = exec_result["columns"]
    delivered_count = sum(1 for row in rows if row["issueType"] == "delivered_not_billed")
    billed_count = sum(1 for row in rows if row["issueType"] == "billed_without_delivery")
    affected_orders = sorted({row["salesOrder"] for row in rows if row["salesOrder"]})

    answer_lines = [
        f"I found {delivered_count} delivered-but-not-billed flow gaps and {billed_count} billed-without-delivery flow gaps."
    ]
    if affected_orders:
        preview = ", ".join(affected_orders[:15])
        answer_lines.extend(["", f"Affected sales orders: {preview}"])
        if len(affected_orders) > 15:
            answer_lines.append(f"...and {len(affected_orders) - 15} more.")

    return {
        "is_on_topic": True,
        "answer": "\n".join(answer_lines),
        "sql": sql,
        "rows": rows[:100],
        "columns": columns,
        "total_rows": len(rows),
    }


def handle_cancelled_billing(conn: sqlite3.Connection) -> dict:
    sql = """
    SELECT
        billingDocument,
        billingDocumentType,
        creationDate,
        cancelledBillingDocument,
        accountingDocument,
        soldToParty,
        totalNetAmount,
        transactionCurrency
    FROM billing_document_headers
    WHERE COALESCE(billingDocumentIsCancelled, 0) = 1
    ORDER BY billingDocument
    """

    exec_result = _validate_and_execute_sql(conn, sql)
    if exec_result["error"] is not None:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {exec_result['error']}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": exec_result["error"],
        }

    rows = exec_result["rows"]
    columns = exec_result["columns"]
    if not rows:
        answer = "No cancelled billing documents were found."
    else:
        preview = ", ".join(row["billingDocument"] for row in rows[:15])
        answer = f"I found {len(rows)} cancelled billing documents.\n\nBilling documents: {preview}"
        if len(rows) > 15:
            answer += f"\n...and {len(rows) - 15} more."

    return {
        "is_on_topic": True,
        "answer": answer,
        "sql": sql,
        "rows": rows[:100],
        "columns": columns,
        "total_rows": len(rows),
    }


def handle_billing_clearing_status(conn: sqlite3.Connection, billing_document: str) -> dict:
    sql = """
    SELECT
        bdh.billingDocument,
        bdh.accountingDocument,
        jei.postingDate,
        jei.clearingDate,
        jei.clearingAccountingDocument,
        jei.amountInTransactionCurrency,
        jei.transactionCurrency
    FROM billing_document_headers bdh
    LEFT JOIN journal_entry_items jei
        ON jei.accountingDocument = bdh.accountingDocument
    WHERE bdh.billingDocument = ?
    ORDER BY jei.accountingDocumentItem
    """

    try:
        cursor = conn.execute(sql, (billing_document,))
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    except sqlite3.Error as e:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {e}",
            "sql": sql.replace("?", f"'{billing_document}'"),
            "rows": [],
            "columns": [],
            "error": str(e),
        }

    if not rows:
        return {
            "is_on_topic": True,
            "answer": f"No billing document was found for {billing_document}.",
            "sql": sql.replace("?", f"'{billing_document}'"),
            "rows": [],
            "columns": columns,
            "total_rows": 0,
        }

    first = rows[0]
    if not first["accountingDocument"]:
        answer = f"Billing document {billing_document} does not have an accounting document, so no clearing status is available."
    elif first["clearingAccountingDocument"]:
        answer = (
            f"Billing document {billing_document} is cleared. "
            f"It is linked to accounting document {first['accountingDocument']} and clearing document {first['clearingAccountingDocument']} on {first['clearingDate']}."
        )
    else:
        answer = (
            f"Billing document {billing_document} is not yet cleared. "
            f"It is linked to accounting document {first['accountingDocument']}."
        )

    return {
        "is_on_topic": True,
        "answer": answer,
        "sql": sql.replace("?", f"'{billing_document}'"),
        "rows": rows[:100],
        "columns": columns,
        "total_rows": len(rows),
    }

def query_to_sql(user_question: str, error_context: str | None = None) -> dict:
    """
    Step 1: Determine if the question is on-topic and generate SQL.
    If error_context is provided, it means a previous SQL attempt failed and
    the LLM should fix its query based on the error message.
    Returns dict with keys: is_on_topic, sql (optional), explanation (optional), message (optional)
    """
    client = get_client()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_question},
    ]
    if error_context:
        messages.append({
            "role": "user",
            "content": (
                f"Your previous SQL query failed with this error:\n{error_context}\n\n"
                "Please fix the query. Use only the tables and columns from the schema above. "
                "Return the corrected JSON response."
            ),
        })
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"is_on_topic": False, "message": "Failed to parse LLM response."}


def format_answer(user_question: str, sql: str, rows: list[dict], col_names: list[str]) -> str:
    """
    Step 2: Format SQL results as a natural-language answer.
    """
    client = get_client()
    data_preview = json.dumps(_compact_rows(rows, limit=12), default=str)
    prompt = (
        f"User question: {user_question}\n\n"
        f"SQL executed: {sql}\n\n"
        f"Columns: {col_names}\n\n"
        f"Result sample ({min(len(rows), 12)} of {len(rows)} rows): {data_preview}"
    )
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": FORMAT_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    return resp.choices[0].message.content


MAX_SQL_RETRIES = 2  # retry up to 2 times on SQL errors


def _validate_and_execute_sql(conn: sqlite3.Connection, sql: str) -> dict:
    """Validate that SQL is read-only and execute it. Returns result dict or error dict."""
    sql_upper = sql.upper().lstrip()
    if not sql_upper.startswith("SELECT") and not sql_upper.startswith("WITH"):
        return {"error": "Only SELECT/WITH queries are allowed.", "rows": [], "columns": []}

    try:
        cursor = conn.execute(sql)
        col_names = [desc[0] for desc in cursor.description] if cursor.description else []
        raw_rows = cursor.fetchall()
        rows = [dict(zip(col_names, row)) for row in raw_rows]
        return {"rows": rows, "columns": col_names, "error": None}
    except sqlite3.Error as e:
        return {"error": str(e), "rows": [], "columns": []}


def run_pipeline(conn: sqlite3.Connection, user_question: str) -> dict:
    """
    Full pipeline: NL question -> SQL -> execute -> formatted answer.
    Includes a retry loop: if the generated SQL fails, the error is fed back
    to the LLM so it can self-correct (up to MAX_SQL_RETRIES attempts).
    Returns dict with: answer, sql, rows, is_on_topic, error (optional)
    """
    # --- Fast local checks (smalltalk, empty input) ---
    local_intent = detect_local_intent(user_question)
    if local_intent:
        return {
            "is_on_topic": local_intent["kind"] != "off_topic",
            "answer": local_intent["message"],
            "sql": None,
            "rows": [],
            "columns": [],
        }

    structured_query = detect_structured_query(user_question)
    if structured_query:
        if structured_query["kind"] == "top_products_by_billing":
            return handle_top_products_by_billing(conn)
        if structured_query["kind"] == "trace_billing_flow":
            return handle_trace_billing_flow(conn, structured_query["billing_document"])
        if structured_query["kind"] == "delivered_not_billed":
            return handle_delivered_not_billed(conn)
        if structured_query["kind"] == "incomplete_flows":
            return handle_incomplete_flows(conn)
        if structured_query["kind"] == "cancelled_billing":
            return handle_cancelled_billing(conn)
        if structured_query["kind"] == "billing_clearing_status":
            return handle_billing_clearing_status(conn, structured_query["billing_document"])

    # --- Step 1: Ask LLM for SQL ---
    error_context = None
    sql = None

    for attempt in range(1 + MAX_SQL_RETRIES):
        try:
            llm_result = query_to_sql(user_question, error_context=error_context)
        except Exception as e:
            return {
                "is_on_topic": True,
                "answer": f"The LLM service is currently unavailable: {e}",
                "sql": None,
                "rows": [],
                "columns": [],
                "error": str(e),
            }

        # Off-topic
        if not llm_result.get("is_on_topic", False):
            return {
                "is_on_topic": False,
                "answer": llm_result.get(
                    "message",
                    "This system is designed to answer questions related to the provided SAP O2C dataset only."
                ),
                "sql": None,
                "rows": [],
                "columns": [],
            }

        sql = llm_result.get("sql", "").strip()
        if not sql:
            return {
                "is_on_topic": True,
                "answer": "I could not generate a SQL query for this question.",
                "sql": None,
                "rows": [],
                "columns": [],
            }

        # --- Step 2: Execute SQL ---
        exec_result = _validate_and_execute_sql(conn, sql)

        if exec_result["error"] is None:
            # Success — proceed to formatting
            rows = exec_result["rows"]
            col_names = exec_result["columns"]
            break
        else:
            # SQL failed — retry with error feedback if attempts remain
            if attempt < MAX_SQL_RETRIES:
                error_context = f"SQL: {sql}\nError: {exec_result['error']}"
                continue
            else:
                # All retries exhausted
                return {
                    "is_on_topic": True,
                    "answer": f"I was unable to build a working query after {1 + MAX_SQL_RETRIES} attempts. Last error: {exec_result['error']}",
                    "sql": sql,
                    "rows": [],
                    "columns": [],
                    "error": exec_result["error"],
                }

    # --- Step 3: Format answer ---
    try:
        answer = format_answer(user_question, sql, rows, col_names)
    except Exception:
        answer = (
            f"I found {len(rows)} row(s), but the answer formatter is currently unavailable. "
            f"You can still inspect the SQL and returned rows below."
        )

    return {
        "is_on_topic": True,
        "answer": answer,
        "sql": sql,
        "rows": rows[:100],
        "columns": col_names,
        "total_rows": len(rows),
    }
