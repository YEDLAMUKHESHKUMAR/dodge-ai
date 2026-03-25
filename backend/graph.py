"""
Graph construction and neighbor-lookup logic.
Nodes and edges are computed on-demand from SQLite via SQL queries,
so the graph stays in sync with the DB and doesn't require in-memory rebuild.
"""
import sqlite3
from typing import Any

# Node type -> display color
NODE_COLORS = {
    "sales_order": "#4A90D9",
    "sales_order_item": "#85C1E9",
    "customer": "#2ECC71",
    "product": "#F39C12",
    "delivery": "#9B59B6",
    "delivery_item": "#C39BD3",
    "billing_document": "#E74C3C",
    "billing_item": "#F1948A",
    "journal_entry": "#F1C40F",
    "payment": "#E67E22",
    "plant": "#95A5A6",
}

NODE_LABELS = {
    "sales_order": "Sales Order",
    "sales_order_item": "SO Item",
    "customer": "Customer",
    "product": "Product",
    "delivery": "Delivery",
    "delivery_item": "Delivery Item",
    "billing_document": "Billing Doc",
    "billing_item": "Billing Item",
    "journal_entry": "Journal Entry",
    "payment": "Payment",
    "plant": "Plant",
}


def make_node(node_type: str, node_id: str, label: str, data: dict) -> dict:
    return {
        "id": f"{node_type}::{node_id}",
        "type": node_type,
        "nodeId": node_id,
        "label": label,
        "color": NODE_COLORS.get(node_type, "#aaa"),
        "typeLabel": NODE_LABELS.get(node_type, node_type),
        "data": data,
    }


def make_link(source_type, source_id, target_type, target_id, label):
    return {
        "source": f"{source_type}::{source_id}",
        "target": f"{target_type}::{target_id}",
        "label": label,
    }


# ---------------------------------------------------------------------------
# Per-entity lookups
# ---------------------------------------------------------------------------

def get_sales_order_node(conn, so_id):
    r = conn.execute(
        "SELECT * FROM sales_order_headers WHERE salesOrder = ?", (so_id,)
    ).fetchone()
    if not r:
        return None
    return make_node("sales_order", so_id, f"SO {so_id}", dict(r))


def get_customer_node(conn, bp_id):
    r = conn.execute(
        "SELECT * FROM business_partners WHERE businessPartner = ?", (bp_id,)
    ).fetchone()
    if not r:
        return None
    name = r["businessPartnerName"] or bp_id
    return make_node("customer", bp_id, name, dict(r))


def get_product_node(conn, product_id):
    r = conn.execute("SELECT * FROM products WHERE product = ?", (product_id,)).fetchone()
    desc = conn.execute(
        "SELECT productDescription FROM product_descriptions WHERE product = ? AND language = 'EN'",
        (product_id,)
    ).fetchone()
    data = dict(r) if r else {"product": product_id}
    if desc:
        data["description"] = desc["productDescription"]
    label = data.get("description") or data.get("productOldId") or product_id
    return make_node("product", product_id, label[:40], data)


def get_delivery_node(conn, del_id):
    r = conn.execute(
        "SELECT * FROM outbound_delivery_headers WHERE deliveryDocument = ?", (del_id,)
    ).fetchone()
    if not r:
        return make_node("delivery", del_id, f"Delivery {del_id}", {"deliveryDocument": del_id})
    return make_node("delivery", del_id, f"Delivery {del_id}", dict(r))


def get_billing_node(conn, bd_id):
    r = conn.execute(
        "SELECT * FROM billing_document_headers WHERE billingDocument = ?", (bd_id,)
    ).fetchone()
    if not r:
        return make_node("billing_document", bd_id, f"Bill {bd_id}", {"billingDocument": bd_id})
    return make_node("billing_document", bd_id, f"Bill {bd_id}", dict(r))


def get_journal_node(conn, acc_doc):
    r = conn.execute(
        "SELECT * FROM journal_entry_items WHERE accountingDocument = ? LIMIT 1", (acc_doc,)
    ).fetchone()
    data = dict(r) if r else {"accountingDocument": acc_doc}
    return make_node("journal_entry", acc_doc, f"JE {acc_doc}", data)


def get_payment_node(conn, clearing_doc):
    r = conn.execute(
        "SELECT * FROM payments WHERE clearingAccountingDocument = ? LIMIT 1", (clearing_doc,)
    ).fetchone()
    data = dict(r) if r else {"clearingAccountingDocument": clearing_doc}
    return make_node("payment", clearing_doc, f"Payment {clearing_doc}", data)


def get_plant_node(conn, plant_id):
    r = conn.execute("SELECT * FROM plants WHERE plant = ?", (plant_id,)).fetchone()
    if not r:
        return make_node("plant", plant_id, f"Plant {plant_id}", {"plant": plant_id})
    return make_node("plant", plant_id, r["plantName"] or plant_id, dict(r))


# ---------------------------------------------------------------------------
# Neighbor expansion - returns {nodes, links} to merge into the frontend graph
# ---------------------------------------------------------------------------

def get_neighbors(conn: sqlite3.Connection, node_type: str, node_id: str) -> dict:
    """Return the node itself + all directly connected nodes and the edges between them."""
    nodes = {}
    links = []

    def add_node(n):
        if n:
            nodes[n["id"]] = n

    def add_link(src_type, src_id, tgt_type, tgt_id, label):
        links.append(make_link(src_type, src_id, tgt_type, tgt_id, label))

    if node_type == "sales_order":
        so = get_sales_order_node(conn, node_id)
        add_node(so)
        if not so:
            return {"nodes": [], "links": []}

        # Customer
        soldto = so["data"].get("soldToParty")
        if soldto:
            add_node(get_customer_node(conn, soldto))
            add_link("customer", soldto, "sales_order", node_id, "PLACED")

        # Items
        items = conn.execute(
            "SELECT * FROM sales_order_items WHERE salesOrder = ?", (node_id,)
        ).fetchall()
        for it in items:
            item_id = f"{node_id}_{it['salesOrderItem']}"
            item_node = make_node(
                "sales_order_item", item_id,
                f"SO {node_id}/{it['salesOrderItem']}",
                dict(it)
            )
            add_node(item_node)
            add_link("sales_order", node_id, "sales_order_item", item_id, "HAS_ITEM")
            # Product
            mat = it["material"]
            if mat:
                add_node(get_product_node(conn, mat))
                add_link("sales_order_item", item_id, "product", mat, "IS_MATERIAL")

        # Deliveries (via delivery items referencing this SO)
        del_docs = conn.execute(
            "SELECT DISTINCT deliveryDocument FROM outbound_delivery_items WHERE referenceSdDocument = ?",
            (node_id,)
        ).fetchall()
        for d in del_docs:
            add_node(get_delivery_node(conn, d["deliveryDocument"]))
            add_link("sales_order", node_id, "delivery", d["deliveryDocument"], "FULFILLED_BY")

    elif node_type == "customer":
        add_node(get_customer_node(conn, node_id))

        # Sales orders placed by this customer
        sos = conn.execute(
            "SELECT salesOrder FROM sales_order_headers WHERE soldToParty = ? LIMIT 20",
            (node_id,)
        ).fetchall()
        for s in sos:
            add_node(get_sales_order_node(conn, s["salesOrder"]))
            add_link("customer", node_id, "sales_order", s["salesOrder"], "PLACED")

        # Billing docs
        bills = conn.execute(
            "SELECT billingDocument FROM billing_document_headers WHERE soldToParty = ? LIMIT 10",
            (node_id,)
        ).fetchall()
        for b in bills:
            add_node(get_billing_node(conn, b["billingDocument"]))
            add_link("customer", node_id, "billing_document", b["billingDocument"], "BILLED_TO")

    elif node_type == "delivery":
        add_node(get_delivery_node(conn, node_id))

        # Delivery items → sales orders
        items = conn.execute(
            "SELECT * FROM outbound_delivery_items WHERE deliveryDocument = ?", (node_id,)
        ).fetchall()
        ref_sos = set()
        for it in items:
            item_key = f"{node_id}_{it['deliveryDocumentItem']}"
            ditem = make_node("delivery_item", item_key,
                              f"Del {node_id}/{it['deliveryDocumentItem']}", dict(it))
            add_node(ditem)
            add_link("delivery", node_id, "delivery_item", item_key, "HAS_ITEM")
            if it["referenceSdDocument"]:
                ref_sos.add(it["referenceSdDocument"])
            if it["plant"]:
                add_node(get_plant_node(conn, it["plant"]))
                add_link("delivery_item", item_key, "plant", it["plant"], "SHIPPED_FROM")

        for so_id in ref_sos:
            add_node(get_sales_order_node(conn, so_id))
            add_link("delivery", node_id, "sales_order", so_id, "FULFILLS")

        # Billing docs that reference this delivery
        bills = conn.execute(
            """SELECT DISTINCT bdi.billingDocument
               FROM billing_document_items bdi
               WHERE bdi.referenceSdDocument = ?""",
            (node_id,)
        ).fetchall()
        for b in bills:
            add_node(get_billing_node(conn, b["billingDocument"]))
            add_link("delivery", node_id, "billing_document", b["billingDocument"], "BILLED_AS")

    elif node_type == "billing_document":
        bd = get_billing_node(conn, node_id)
        add_node(bd)

        # Customer
        soldto = bd["data"].get("soldToParty") if bd else None
        if soldto:
            add_node(get_customer_node(conn, soldto))
            add_link("customer", soldto, "billing_document", node_id, "BILLED_TO")

        # Items + their delivery references
        items = conn.execute(
            "SELECT * FROM billing_document_items WHERE billingDocument = ?", (node_id,)
        ).fetchall()
        del_docs = set()
        for it in items:
            bitem_id = f"{node_id}_{it['billingDocumentItem']}"
            bitem = make_node("billing_item", bitem_id,
                              f"Bill {node_id}/{it['billingDocumentItem']}", dict(it))
            add_node(bitem)
            add_link("billing_document", node_id, "billing_item", bitem_id, "HAS_ITEM")
            if it["referenceSdDocument"]:
                del_docs.add(it["referenceSdDocument"])
            if it["material"]:
                add_node(get_product_node(conn, it["material"]))
                add_link("billing_item", bitem_id, "product", it["material"], "IS_MATERIAL")

        for del_id in del_docs:
            add_node(get_delivery_node(conn, del_id))
            add_link("billing_document", node_id, "delivery", del_id, "BILLS")

        # Journal entry
        acc_doc = bd["data"].get("accountingDocument") if bd else None
        if acc_doc:
            je = get_journal_node(conn, acc_doc)
            add_node(je)
            add_link("billing_document", node_id, "journal_entry", acc_doc, "GENERATED")
            # Payment
            clearing = conn.execute(
                "SELECT DISTINCT clearingAccountingDocument FROM journal_entry_items WHERE accountingDocument = ?",
                (acc_doc,)
            ).fetchone()
            if clearing and clearing["clearingAccountingDocument"]:
                add_node(get_payment_node(conn, clearing["clearingAccountingDocument"]))
                add_link("journal_entry", acc_doc, "payment",
                         clearing["clearingAccountingDocument"], "CLEARED_BY")

    elif node_type == "journal_entry":
        add_node(get_journal_node(conn, node_id))
        # Back-link to billing doc
        bd = conn.execute(
            "SELECT billingDocument FROM billing_document_headers WHERE accountingDocument = ?",
            (node_id,)
        ).fetchone()
        if bd:
            add_node(get_billing_node(conn, bd["billingDocument"]))
            add_link("billing_document", bd["billingDocument"], "journal_entry", node_id, "GENERATED")
        # Payment
        clearing = conn.execute(
            "SELECT DISTINCT clearingAccountingDocument FROM journal_entry_items WHERE accountingDocument = ?",
            (node_id,)
        ).fetchone()
        if clearing and clearing["clearingAccountingDocument"]:
            add_node(get_payment_node(conn, clearing["clearingAccountingDocument"]))
            add_link("journal_entry", node_id, "payment",
                     clearing["clearingAccountingDocument"], "CLEARED_BY")

    elif node_type == "payment":
        add_node(get_payment_node(conn, node_id))
        # Journal entries cleared by this payment
        jes = conn.execute(
            "SELECT DISTINCT accountingDocument FROM journal_entry_items WHERE clearingAccountingDocument = ?",
            (node_id,)
        ).fetchall()
        for je in jes:
            add_node(get_journal_node(conn, je["accountingDocument"]))
            add_link("journal_entry", je["accountingDocument"], "payment", node_id, "CLEARED_BY")

    elif node_type == "product":
        add_node(get_product_node(conn, node_id))
        # Sales orders containing this product
        sos = conn.execute(
            "SELECT DISTINCT salesOrder FROM sales_order_items WHERE material = ? LIMIT 10",
            (node_id,)
        ).fetchall()
        for s in sos:
            add_node(get_sales_order_node(conn, s["salesOrder"]))
            add_link("sales_order", s["salesOrder"], "product", node_id, "CONTAINS")

    elif node_type == "plant":
        add_node(get_plant_node(conn, node_id))
        # Deliveries from this plant
        dels = conn.execute(
            "SELECT DISTINCT deliveryDocument FROM outbound_delivery_items WHERE plant = ? LIMIT 10",
            (node_id,)
        ).fetchall()
        for d in dels:
            add_node(get_delivery_node(conn, d["deliveryDocument"]))
            add_link("delivery", d["deliveryDocument"], "plant", node_id, "SHIPPED_FROM")

    return {
        "nodes": list(nodes.values()),
        "links": links,
    }


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

def search_nodes(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[dict]:
    """Full-text search across key identifier and name fields."""
    q = f"%{query}%"
    results = []

    # Sales orders
    rows = conn.execute(
        "SELECT salesOrder FROM sales_order_headers WHERE salesOrder LIKE ? LIMIT 5", (q,)
    ).fetchall()
    for r in rows:
        results.append({"type": "sales_order", "id": r["salesOrder"],
                        "label": f"Sales Order {r['salesOrder']}"})

    # Customers
    rows = conn.execute(
        """SELECT businessPartner, businessPartnerName FROM business_partners
           WHERE businessPartner LIKE ? OR businessPartnerName LIKE ? LIMIT 5""",
        (q, q)
    ).fetchall()
    for r in rows:
        results.append({"type": "customer", "id": r["businessPartner"],
                        "label": r["businessPartnerName"] or r["businessPartner"]})

    # Billing documents
    rows = conn.execute(
        "SELECT billingDocument FROM billing_document_headers WHERE billingDocument LIKE ? LIMIT 5", (q,)
    ).fetchall()
    for r in rows:
        results.append({"type": "billing_document", "id": r["billingDocument"],
                        "label": f"Billing Doc {r['billingDocument']}"})

    # Deliveries
    rows = conn.execute(
        "SELECT deliveryDocument FROM outbound_delivery_headers WHERE deliveryDocument LIKE ? LIMIT 5", (q,)
    ).fetchall()
    for r in rows:
        results.append({"type": "delivery", "id": r["deliveryDocument"],
                        "label": f"Delivery {r['deliveryDocument']}"})

    # Products
    rows = conn.execute(
        """SELECT p.product, COALESCE(pd.productDescription, p.productOldId, p.product) as label
           FROM products p
           LEFT JOIN product_descriptions pd ON pd.product = p.product AND pd.language = 'EN'
           WHERE p.product LIKE ? OR p.productOldId LIKE ? OR pd.productDescription LIKE ?
           LIMIT 5""",
        (q, q, q)
    ).fetchall()
    for r in rows:
        results.append({"type": "product", "id": r["product"], "label": r["label"]})

    # Journal entries
    rows = conn.execute(
        "SELECT DISTINCT accountingDocument FROM journal_entry_items WHERE accountingDocument LIKE ? LIMIT 3",
        (q,)
    ).fetchall()
    for r in rows:
        results.append({"type": "journal_entry", "id": r["accountingDocument"],
                        "label": f"Journal Entry {r['accountingDocument']}"})

    # Plants
    rows = conn.execute(
        "SELECT plant, plantName FROM plants WHERE plant LIKE ? OR plantName LIKE ? LIMIT 3",
        (q, q)
    ).fetchall()
    for r in rows:
        results.append({"type": "plant", "id": r["plant"],
                        "label": r["plantName"] or r["plant"]})

    return results[:limit]


# ---------------------------------------------------------------------------
# Overview graph - a representative sample of the O2C flow
# ---------------------------------------------------------------------------

def get_overview_graph(conn: sqlite3.Connection, sample_size: int = 8) -> dict:
    """Return a sample O2C flow graph for initial visualization."""
    nodes = {}
    links = []

    def add_node(n):
        if n:
            nodes[n["id"]] = n

    def add_link(src_type, src_id, tgt_type, tgt_id, label):
        links.append(make_link(src_type, src_id, tgt_type, tgt_id, label))

    # Pick sample billing docs that have accounting documents (complete flows)
    bills = conn.execute(
        """SELECT b.billingDocument, b.soldToParty, b.accountingDocument
           FROM billing_document_headers b
           WHERE b.accountingDocument != '' AND b.billingDocumentIsCancelled = 0
           LIMIT ?""",
        (sample_size,)
    ).fetchall()

    for b in bills:
        bd_id = b["billingDocument"]
        add_node(get_billing_node(conn, bd_id))

        # Customer
        if b["soldToParty"]:
            add_node(get_customer_node(conn, b["soldToParty"]))
            add_link("customer", b["soldToParty"], "billing_document", bd_id, "BILLED_TO")

        # Journal entry
        if b["accountingDocument"]:
            add_node(get_journal_node(conn, b["accountingDocument"]))
            add_link("billing_document", bd_id, "journal_entry", b["accountingDocument"], "GENERATED")
            # Payment
            clearing = conn.execute(
                "SELECT DISTINCT clearingAccountingDocument FROM journal_entry_items WHERE accountingDocument = ?",
                (b["accountingDocument"],)
            ).fetchone()
            if clearing and clearing["clearingAccountingDocument"]:
                add_node(get_payment_node(conn, clearing["clearingAccountingDocument"]))
                add_link("journal_entry", b["accountingDocument"],
                         "payment", clearing["clearingAccountingDocument"], "CLEARED_BY")

        # Delivery via billing item
        del_doc = conn.execute(
            "SELECT referenceSdDocument FROM billing_document_items WHERE billingDocument = ? LIMIT 1",
            (bd_id,)
        ).fetchone()
        if del_doc and del_doc["referenceSdDocument"]:
            del_id = del_doc["referenceSdDocument"]
            add_node(get_delivery_node(conn, del_id))
            add_link("billing_document", bd_id, "delivery", del_id, "BILLS")

            # Sales order via delivery item
            so_ref = conn.execute(
                "SELECT referenceSdDocument FROM outbound_delivery_items WHERE deliveryDocument = ? LIMIT 1",
                (del_id,)
            ).fetchone()
            if so_ref and so_ref["referenceSdDocument"]:
                so_id = so_ref["referenceSdDocument"]
                add_node(get_sales_order_node(conn, so_id))
                add_link("sales_order", so_id, "delivery", del_id, "FULFILLED_BY")
                add_link("customer", b["soldToParty"], "sales_order", so_id, "PLACED")

    return {"nodes": list(nodes.values()), "links": links}


# ---------------------------------------------------------------------------
# Full flow trace for a billing document
# ---------------------------------------------------------------------------

def trace_billing_flow(conn: sqlite3.Connection, billing_doc_id: str) -> dict:
    """Trace the complete O2C flow for a given billing document."""
    nodes = {}
    links = []

    def add_node(n):
        if n:
            nodes[n["id"]] = n

    def add_link(src_type, src_id, tgt_type, tgt_id, label):
        links.append(make_link(src_type, src_id, tgt_type, tgt_id, label))

    bd = get_billing_node(conn, billing_doc_id)
    add_node(bd)
    if not bd:
        return {"nodes": [], "links": [], "flow": []}

    flow = [{"step": "Billing Document", "id": billing_doc_id}]

    # Customer
    soldto = bd["data"].get("soldToParty")
    if soldto:
        add_node(get_customer_node(conn, soldto))
        add_link("customer", soldto, "billing_document", billing_doc_id, "BILLED_TO")

    # Delivery docs referenced by billing items
    del_docs = conn.execute(
        "SELECT DISTINCT referenceSdDocument FROM billing_document_items WHERE billingDocument = ?",
        (billing_doc_id,)
    ).fetchall()

    for d in del_docs:
        del_id = d["referenceSdDocument"]
        add_node(get_delivery_node(conn, del_id))
        add_link("billing_document", billing_doc_id, "delivery", del_id, "BILLS")
        flow.append({"step": "Outbound Delivery", "id": del_id})

        # Sales orders via delivery items
        so_refs = conn.execute(
            "SELECT DISTINCT referenceSdDocument FROM outbound_delivery_items WHERE deliveryDocument = ?",
            (del_id,)
        ).fetchall()
        for s in so_refs:
            so_id = s["referenceSdDocument"]
            add_node(get_sales_order_node(conn, so_id))
            add_link("sales_order", so_id, "delivery", del_id, "FULFILLED_BY")
            flow.insert(0, {"step": "Sales Order", "id": so_id})
            if soldto:
                add_link("customer", soldto, "sales_order", so_id, "PLACED")

    # Journal entry
    acc_doc = bd["data"].get("accountingDocument")
    if acc_doc:
        add_node(get_journal_node(conn, acc_doc))
        add_link("billing_document", billing_doc_id, "journal_entry", acc_doc, "GENERATED")
        flow.append({"step": "Journal Entry", "id": acc_doc})

        # Payment
        clearing = conn.execute(
            "SELECT DISTINCT clearingAccountingDocument FROM journal_entry_items WHERE accountingDocument = ?",
            (acc_doc,)
        ).fetchone()
        if clearing and clearing["clearingAccountingDocument"]:
            clr = clearing["clearingAccountingDocument"]
            add_node(get_payment_node(conn, clr))
            add_link("journal_entry", acc_doc, "payment", clr, "CLEARED_BY")
            flow.append({"step": "Payment", "id": clr})

    return {"nodes": list(nodes.values()), "links": links, "flow": flow}
