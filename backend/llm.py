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
"""

FORMAT_SYSTEM_PROMPT = """You are a business data analyst. Given a SQL query result,
write a clear, concise natural-language answer to the user's question.
- Be factual and precise
- Use numbers and names from the data
- If the result is empty, say so clearly
- Format lists nicely
- Keep the answer focused and professional
- Do not mention SQL or technical details
"""

DOMAIN_KEYWORDS = {
    "order", "orders", "sales order", "delivery", "deliveries", "billing",
    "billing document", "billing documents", "invoice", "invoices", "payment",
    "payments", "customer", "customers", "product", "products", "plant", "plants",
    "journal", "receivable", "flow", "sap", "o2c",
}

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

    if not any(keyword in normalized for keyword in DOMAIN_KEYWORDS):
        return {
            "kind": "off_topic",
            "message": "This system is designed to answer questions related to the provided SAP O2C dataset only.",
        }

    return None

def query_to_sql(user_question: str) -> dict:
    """
    Step 1: Determine if the question is on-topic and generate SQL.
    Returns dict with keys: is_on_topic, sql (optional), explanation (optional), message (optional)
    """
    client = get_client()
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_question},
        ],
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


def run_pipeline(conn: sqlite3.Connection, user_question: str) -> dict:
    """
    Full pipeline: NL question -> SQL -> execute -> formatted answer.
    Returns dict with: answer, sql, rows, is_on_topic, error (optional)
    """
    local_intent = detect_local_intent(user_question)
    if local_intent:
        return {
            "is_on_topic": local_intent["kind"] != "off_topic",
            "answer": local_intent["message"],
            "sql": None,
            "rows": [],
            "columns": [],
        }

    try:
        llm_result = query_to_sql(user_question)
    except Exception as e:
        return {
            "is_on_topic": True,
            "answer": f"The LLM service is currently unavailable: {e}",
            "sql": None,
            "rows": [],
            "columns": [],
            "error": str(e),
        }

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

    sql_upper = sql.upper().lstrip()
    if not sql_upper.startswith("SELECT") and not sql_upper.startswith("WITH"):
        return {
            "is_on_topic": True,
            "answer": "Only read queries are allowed on this dataset.",
            "sql": sql,
            "rows": [],
            "columns": [],
        }

    try:
        cursor = conn.execute(sql)
        col_names = [desc[0] for desc in cursor.description] if cursor.description else []
        raw_rows = cursor.fetchall()
        rows = [dict(zip(col_names, row)) for row in raw_rows]
    except sqlite3.Error as e:
        return {
            "is_on_topic": True,
            "answer": f"Database error while executing query: {e}",
            "sql": sql,
            "rows": [],
            "columns": [],
            "error": str(e),
        }

    try:
        answer = format_answer(user_question, sql, rows, col_names)
    except Exception as e:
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
