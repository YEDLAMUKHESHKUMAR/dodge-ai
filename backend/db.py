"""
SQLite ingestion layer - loads all JSONL files into a structured SQLite database.
"""
import json
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "sap-o2c-data"
DB_PATH = Path(__file__).parent / "data" / "sap_o2c.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _float(v):
    try:
        return float(v) if v not in (None, "", "null") else None
    except (ValueError, TypeError):
        return None


def _int(v):
    try:
        return int(v) if v not in (None, "", "null") else None
    except (ValueError, TypeError):
        return None


def _bool(v):
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, int):
        return v
    return None


def read_jsonl_dir(entity: str) -> list[dict]:
    dir_path = DATA_DIR / entity
    records = []
    if dir_path.exists():
        for f in sorted(dir_path.glob("*.jsonl")):
            with open(f, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
    return records


def create_tables(conn: sqlite3.Connection):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS sales_order_headers (
        salesOrder TEXT PRIMARY KEY,
        salesOrderType TEXT,
        salesOrganization TEXT,
        distributionChannel TEXT,
        soldToParty TEXT,
        creationDate TEXT,
        totalNetAmount REAL,
        overallDeliveryStatus TEXT,
        overallOrdReltdBillgStatus TEXT,
        transactionCurrency TEXT,
        requestedDeliveryDate TEXT,
        customerPaymentTerms TEXT,
        incotermsClassification TEXT,
        incotermsLocation1 TEXT
    );

    CREATE TABLE IF NOT EXISTS sales_order_items (
        salesOrder TEXT,
        salesOrderItem TEXT,
        salesOrderItemCategory TEXT,
        material TEXT,
        requestedQuantity REAL,
        requestedQuantityUnit TEXT,
        netAmount REAL,
        materialGroup TEXT,
        productionPlant TEXT,
        storageLocation TEXT,
        PRIMARY KEY (salesOrder, salesOrderItem)
    );

    CREATE TABLE IF NOT EXISTS sales_order_schedule_lines (
        salesOrder TEXT,
        salesOrderItem TEXT,
        scheduleLine TEXT,
        confirmedDeliveryDate TEXT,
        orderQuantityUnit TEXT,
        confdOrderQtyByMatlAvailCheck REAL,
        PRIMARY KEY (salesOrder, salesOrderItem, scheduleLine)
    );

    CREATE TABLE IF NOT EXISTS outbound_delivery_headers (
        deliveryDocument TEXT PRIMARY KEY,
        creationDate TEXT,
        overallGoodsMovementStatus TEXT,
        overallPickingStatus TEXT,
        shippingPoint TEXT,
        deliveryBlockReason TEXT,
        actualGoodsMovementDate TEXT
    );

    CREATE TABLE IF NOT EXISTS outbound_delivery_items (
        deliveryDocument TEXT,
        deliveryDocumentItem TEXT,
        actualDeliveryQuantity REAL,
        deliveryQuantityUnit TEXT,
        plant TEXT,
        referenceSdDocument TEXT,
        referenceSdDocumentItem TEXT,
        storageLocation TEXT,
        PRIMARY KEY (deliveryDocument, deliveryDocumentItem)
    );

    CREATE TABLE IF NOT EXISTS billing_document_headers (
        billingDocument TEXT PRIMARY KEY,
        billingDocumentType TEXT,
        creationDate TEXT,
        billingDocumentDate TEXT,
        totalNetAmount REAL,
        transactionCurrency TEXT,
        companyCode TEXT,
        fiscalYear TEXT,
        accountingDocument TEXT,
        soldToParty TEXT,
        billingDocumentIsCancelled INTEGER,
        cancelledBillingDocument TEXT
    );

    CREATE TABLE IF NOT EXISTS billing_document_items (
        billingDocument TEXT,
        billingDocumentItem TEXT,
        material TEXT,
        billingQuantity REAL,
        billingQuantityUnit TEXT,
        netAmount REAL,
        referenceSdDocument TEXT,
        referenceSdDocumentItem TEXT,
        PRIMARY KEY (billingDocument, billingDocumentItem)
    );

    CREATE TABLE IF NOT EXISTS billing_document_cancellations (
        billingDocument TEXT PRIMARY KEY,
        billingDocumentType TEXT,
        creationDate TEXT,
        billingDocumentIsCancelled INTEGER,
        cancelledBillingDocument TEXT,
        accountingDocument TEXT,
        soldToParty TEXT,
        totalNetAmount REAL,
        transactionCurrency TEXT,
        companyCode TEXT,
        fiscalYear TEXT
    );

    CREATE TABLE IF NOT EXISTS journal_entry_items (
        accountingDocument TEXT,
        accountingDocumentItem TEXT,
        companyCode TEXT,
        fiscalYear TEXT,
        glAccount TEXT,
        referenceDocument TEXT,
        amountInTransactionCurrency REAL,
        transactionCurrency TEXT,
        customer TEXT,
        postingDate TEXT,
        clearingDate TEXT,
        clearingAccountingDocument TEXT,
        profitCenter TEXT,
        accountingDocumentType TEXT,
        PRIMARY KEY (accountingDocument, accountingDocumentItem)
    );

    CREATE TABLE IF NOT EXISTS payments (
        accountingDocument TEXT,
        accountingDocumentItem TEXT,
        clearingAccountingDocument TEXT,
        clearingDate TEXT,
        amountInTransactionCurrency REAL,
        transactionCurrency TEXT,
        customer TEXT,
        postingDate TEXT,
        PRIMARY KEY (accountingDocument, accountingDocumentItem)
    );

    CREATE TABLE IF NOT EXISTS business_partners (
        businessPartner TEXT PRIMARY KEY,
        customer TEXT,
        businessPartnerName TEXT,
        businessPartnerFullName TEXT,
        businessPartnerCategory TEXT,
        businessPartnerIsBlocked INTEGER,
        isMarkedForArchiving INTEGER,
        creationDate TEXT,
        lastChangeDate TEXT
    );

    CREATE TABLE IF NOT EXISTS business_partner_addresses (
        businessPartner TEXT,
        addressId TEXT,
        cityName TEXT,
        country TEXT,
        postalCode TEXT,
        region TEXT,
        streetName TEXT,
        addressTimeZone TEXT,
        PRIMARY KEY (businessPartner, addressId)
    );

    CREATE TABLE IF NOT EXISTS products (
        product TEXT PRIMARY KEY,
        productType TEXT,
        productOldId TEXT,
        grossWeight REAL,
        weightUnit TEXT,
        netWeight REAL,
        productGroup TEXT,
        baseUnit TEXT,
        division TEXT,
        industrySector TEXT,
        isMarkedForDeletion INTEGER,
        creationDate TEXT
    );

    CREATE TABLE IF NOT EXISTS product_descriptions (
        product TEXT,
        language TEXT,
        productDescription TEXT,
        PRIMARY KEY (product, language)
    );

    CREATE TABLE IF NOT EXISTS plants (
        plant TEXT PRIMARY KEY,
        plantName TEXT,
        salesOrganization TEXT,
        factoryCalendar TEXT,
        distributionChannel TEXT,
        division TEXT
    );

    CREATE TABLE IF NOT EXISTS product_plants (
        product TEXT,
        plant TEXT,
        PRIMARY KEY (product, plant)
    );

    -- Indexes for common join patterns
    CREATE INDEX IF NOT EXISTS idx_soi_salesorder ON sales_order_items(salesOrder);
    CREATE INDEX IF NOT EXISTS idx_soi_material ON sales_order_items(material);
    CREATE INDEX IF NOT EXISTS idx_odi_refso ON outbound_delivery_items(referenceSdDocument);
    CREATE INDEX IF NOT EXISTS idx_odi_deldoc ON outbound_delivery_items(deliveryDocument);
    CREATE INDEX IF NOT EXISTS idx_bdi_billdoc ON billing_document_items(billingDocument);
    CREATE INDEX IF NOT EXISTS idx_bdi_refsdoc ON billing_document_items(referenceSdDocument);
    CREATE INDEX IF NOT EXISTS idx_bdh_accdoc ON billing_document_headers(accountingDocument);
    CREATE INDEX IF NOT EXISTS idx_jei_accdoc ON journal_entry_items(accountingDocument);
    CREATE INDEX IF NOT EXISTS idx_jei_refdoc ON journal_entry_items(referenceDocument);
    CREATE INDEX IF NOT EXISTS idx_jei_clearing ON journal_entry_items(clearingAccountingDocument);
    CREATE INDEX IF NOT EXISTS idx_pay_clearing ON payments(clearingAccountingDocument);
    CREATE INDEX IF NOT EXISTS idx_soh_soldto ON sales_order_headers(soldToParty);
    CREATE INDEX IF NOT EXISTS idx_bdh_soldto ON billing_document_headers(soldToParty);
    """)
    conn.commit()


def load_all_data():
    """Ingest all JSONL data into SQLite. Idempotent - skips if already loaded."""
    conn = get_connection()
    create_tables(conn)

    # Check if already loaded
    count = conn.execute("SELECT COUNT(*) FROM sales_order_headers").fetchone()[0]
    if count > 0:
        print(f"Data already loaded ({count} sales orders). Skipping ingestion.")
        conn.close()
        return

    print("Loading data into SQLite...")

    # --- Sales Order Headers ---
    rows = read_jsonl_dir("sales_order_headers")
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_headers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get("salesOrder"), r.get("salesOrderType"), r.get("salesOrganization"),
          r.get("distributionChannel"), r.get("soldToParty"), r.get("creationDate"),
          _float(r.get("totalNetAmount")), r.get("overallDeliveryStatus"),
          r.get("overallOrdReltdBillgStatus"), r.get("transactionCurrency"),
          r.get("requestedDeliveryDate"), r.get("customerPaymentTerms"),
          r.get("incotermsClassification"), r.get("incotermsLocation1")) for r in rows]
    )
    print(f"  sales_order_headers: {len(rows)}")

    # --- Sales Order Items ---
    rows = read_jsonl_dir("sales_order_items")
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_items VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(r.get("salesOrder"), r.get("salesOrderItem"), r.get("salesOrderItemCategory"),
          r.get("material"), _float(r.get("requestedQuantity")), r.get("requestedQuantityUnit"),
          _float(r.get("netAmount")), r.get("materialGroup"), r.get("productionPlant"),
          r.get("storageLocation")) for r in rows]
    )
    print(f"  sales_order_items: {len(rows)}")

    # --- Sales Order Schedule Lines ---
    rows = read_jsonl_dir("sales_order_schedule_lines")
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_schedule_lines VALUES (?,?,?,?,?,?)",
        [(r.get("salesOrder"), r.get("salesOrderItem"), r.get("scheduleLine"),
          r.get("confirmedDeliveryDate"), r.get("orderQuantityUnit"),
          _float(r.get("confdOrderQtyByMatlAvailCheck"))) for r in rows]
    )
    print(f"  sales_order_schedule_lines: {len(rows)}")

    # --- Outbound Delivery Headers ---
    rows = read_jsonl_dir("outbound_delivery_headers")
    conn.executemany(
        "INSERT OR REPLACE INTO outbound_delivery_headers VALUES (?,?,?,?,?,?,?)",
        [(r.get("deliveryDocument"), r.get("creationDate"),
          r.get("overallGoodsMovementStatus"), r.get("overallPickingStatus"),
          r.get("shippingPoint"), r.get("deliveryBlockReason"),
          r.get("actualGoodsMovementDate")) for r in rows]
    )
    print(f"  outbound_delivery_headers: {len(rows)}")

    # --- Outbound Delivery Items ---
    rows = read_jsonl_dir("outbound_delivery_items")
    conn.executemany(
        "INSERT OR REPLACE INTO outbound_delivery_items VALUES (?,?,?,?,?,?,?,?)",
        [(r.get("deliveryDocument"), r.get("deliveryDocumentItem"),
          _float(r.get("actualDeliveryQuantity")), r.get("deliveryQuantityUnit"),
          r.get("plant"), r.get("referenceSdDocument"), r.get("referenceSdDocumentItem"),
          r.get("storageLocation")) for r in rows]
    )
    print(f"  outbound_delivery_items: {len(rows)}")

    # --- Billing Document Headers ---
    rows = read_jsonl_dir("billing_document_headers")
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_headers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get("billingDocument"), r.get("billingDocumentType"), r.get("creationDate"),
          r.get("billingDocumentDate"), _float(r.get("totalNetAmount")),
          r.get("transactionCurrency"), r.get("companyCode"), r.get("fiscalYear"),
          r.get("accountingDocument"), r.get("soldToParty"),
          _bool(r.get("billingDocumentIsCancelled")), r.get("cancelledBillingDocument")) for r in rows]
    )
    print(f"  billing_document_headers: {len(rows)}")

    # --- Billing Document Items ---
    rows = read_jsonl_dir("billing_document_items")
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_items VALUES (?,?,?,?,?,?,?,?)",
        [(r.get("billingDocument"), r.get("billingDocumentItem"), r.get("material"),
          _float(r.get("billingQuantity")), r.get("billingQuantityUnit"),
          _float(r.get("netAmount")), r.get("referenceSdDocument"),
          r.get("referenceSdDocumentItem")) for r in rows]
    )
    print(f"  billing_document_items: {len(rows)}")

    # --- Billing Document Cancellations ---
    rows = read_jsonl_dir("billing_document_cancellations")
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_cancellations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get("billingDocument"), r.get("billingDocumentType"), r.get("creationDate"),
          _bool(r.get("billingDocumentIsCancelled")), r.get("cancelledBillingDocument"),
          r.get("accountingDocument"), r.get("soldToParty"),
          _float(r.get("totalNetAmount")), r.get("transactionCurrency"),
          r.get("companyCode"), r.get("fiscalYear")) for r in rows]
    )
    print(f"  billing_document_cancellations: {len(rows)}")

    # --- Journal Entry Items ---
    rows = read_jsonl_dir("journal_entry_items_accounts_receivable")
    conn.executemany(
        "INSERT OR REPLACE INTO journal_entry_items VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get("accountingDocument"), r.get("accountingDocumentItem"),
          r.get("companyCode"), r.get("fiscalYear"), r.get("glAccount"),
          r.get("referenceDocument"), _float(r.get("amountInTransactionCurrency")),
          r.get("transactionCurrency"), r.get("customer"), r.get("postingDate"),
          r.get("clearingDate"), r.get("clearingAccountingDocument"),
          r.get("profitCenter"), r.get("accountingDocumentType")) for r in rows]
    )
    print(f"  journal_entry_items: {len(rows)}")

    # --- Payments ---
    rows = read_jsonl_dir("payments_accounts_receivable")
    conn.executemany(
        "INSERT OR REPLACE INTO payments VALUES (?,?,?,?,?,?,?,?)",
        [(r.get("accountingDocument"), r.get("accountingDocumentItem"),
          r.get("clearingAccountingDocument"), r.get("clearingDate"),
          _float(r.get("amountInTransactionCurrency")), r.get("transactionCurrency"),
          r.get("customer"), r.get("postingDate")) for r in rows]
    )
    print(f"  payments: {len(rows)}")

    # --- Business Partners ---
    rows = read_jsonl_dir("business_partners")
    conn.executemany(
        "INSERT OR REPLACE INTO business_partners VALUES (?,?,?,?,?,?,?,?,?)",
        [(r.get("businessPartner"), r.get("customer"),
          r.get("businessPartnerName"), r.get("businessPartnerFullName"),
          r.get("businessPartnerCategory"), _bool(r.get("businessPartnerIsBlocked")),
          _bool(r.get("isMarkedForArchiving")), r.get("creationDate"),
          r.get("lastChangeDate")) for r in rows]
    )
    print(f"  business_partners: {len(rows)}")

    # --- Business Partner Addresses ---
    rows = read_jsonl_dir("business_partner_addresses")
    conn.executemany(
        "INSERT OR REPLACE INTO business_partner_addresses VALUES (?,?,?,?,?,?,?,?)",
        [(r.get("businessPartner"), r.get("addressId"), r.get("cityName"),
          r.get("country"), r.get("postalCode"), r.get("region"),
          r.get("streetName"), r.get("addressTimeZone")) for r in rows]
    )
    print(f"  business_partner_addresses: {len(rows)}")

    # --- Products ---
    rows = read_jsonl_dir("products")
    conn.executemany(
        "INSERT OR REPLACE INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get("product"), r.get("productType"), r.get("productOldId"),
          _float(r.get("grossWeight")), r.get("weightUnit"), _float(r.get("netWeight")),
          r.get("productGroup"), r.get("baseUnit"), r.get("division"),
          r.get("industrySector"), _bool(r.get("isMarkedForDeletion")),
          r.get("creationDate")) for r in rows]
    )
    print(f"  products: {len(rows)}")

    # --- Product Descriptions ---
    rows = read_jsonl_dir("product_descriptions")
    conn.executemany(
        "INSERT OR REPLACE INTO product_descriptions VALUES (?,?,?)",
        [(r.get("product"), r.get("language"), r.get("productDescription")) for r in rows]
    )
    print(f"  product_descriptions: {len(rows)}")

    # --- Plants ---
    rows = read_jsonl_dir("plants")
    conn.executemany(
        "INSERT OR REPLACE INTO plants VALUES (?,?,?,?,?,?)",
        [(r.get("plant"), r.get("plantName"), r.get("salesOrganization"),
          r.get("factoryCalendar"), r.get("distributionChannel"), r.get("division")) for r in rows]
    )
    print(f"  plants: {len(rows)}")

    # --- Product Plants ---
    rows = read_jsonl_dir("product_plants")
    conn.executemany(
        "INSERT OR REPLACE INTO product_plants VALUES (?,?)",
        [(r.get("product"), r.get("plant")) for r in rows]
    )
    print(f"  product_plants: {len(rows)}")

    conn.commit()
    conn.close()
    print("Data loading complete.")


def get_stats(conn: sqlite3.Connection) -> dict:
    tables = [
        "sales_order_headers", "sales_order_items", "outbound_delivery_headers",
        "outbound_delivery_items", "billing_document_headers", "billing_document_items",
        "journal_entry_items", "payments", "business_partners", "products",
        "product_descriptions", "plants"
    ]
    stats = {}
    for t in tables:
        row = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()
        stats[t] = row[0]
    return stats
