"""
FastAPI backend for the SAP O2C Graph Intelligence System.
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from backend.db import load_all_data, get_connection, get_stats
    from backend.graph import (
        get_neighbors, search_nodes, get_overview_graph,
        trace_billing_flow, NODE_COLORS, NODE_LABELS,
    )
    from backend.llm import run_pipeline
except ImportError:
    from db import load_all_data, get_connection, get_stats
    from graph import (
        get_neighbors, search_nodes, get_overview_graph,
        trace_billing_flow, NODE_COLORS, NODE_LABELS,
    )
    from llm import run_pipeline



# ---------------------------------------------------------------------------
# App lifecycle
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting up: loading data...")
    load_all_data()
    print("Ready.")
    yield


app = FastAPI(title="SAP O2C Graph Intelligence", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    question: str
    history: list[dict] = []  # unused for now, reserved for future memory


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/stats")
def stats():
    conn = get_connection()
    try:
        return get_stats(conn)
    finally:
        conn.close()


@app.get("/api/graph/overview")
def graph_overview(sample: int = Query(8, ge=1, le=30)):
    conn = get_connection()
    try:
        return get_overview_graph(conn, sample_size=sample)
    finally:
        conn.close()


@app.get("/api/graph/search")
def graph_search(q: str = Query(..., min_length=1), limit: int = Query(20, ge=1, le=50)):
    conn = get_connection()
    try:
        results = search_nodes(conn, q, limit=limit)
        return {"results": results}
    finally:
        conn.close()


@app.get("/api/graph/node/{node_type}/{node_id}")
def graph_node(node_type: str, node_id: str):
    valid_types = {
        "sales_order", "customer", "product", "delivery",
        "billing_document", "journal_entry", "payment", "plant",
    }
    if node_type not in valid_types:
        raise HTTPException(400, f"Unknown node type: {node_type}")
    conn = get_connection()
    try:
        data = get_neighbors(conn, node_type, node_id)
        if not data["nodes"]:
            raise HTTPException(404, f"Node not found: {node_type}/{node_id}")
        return data
    finally:
        conn.close()


@app.get("/api/graph/flow/{billing_doc_id}")
def billing_flow(billing_doc_id: str):
    conn = get_connection()
    try:
        result = trace_billing_flow(conn, billing_doc_id)
        if not result["nodes"]:
            raise HTTPException(404, f"Billing document not found: {billing_doc_id}")
        return result
    finally:
        conn.close()


@app.get("/api/graph/meta")
def graph_meta():
    """Return node type colors and labels for the legend."""
    return {
        "nodeColors": NODE_COLORS,
        "nodeLabels": NODE_LABELS,
    }


@app.post("/api/chat")
def chat(req: ChatRequest):
    if not req.question.strip():
        raise HTTPException(400, "Question cannot be empty.")
    conn = get_connection()
    try:
        result = run_pipeline(conn, req.question.strip())
        return result
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
