# SAP O2C Graph Intelligence

A graph-based exploration and query system for SAP-style Order-to-Cash data.

This project ingests fragmented ERP records from JSONL files, models them as connected business entities, visualizes the graph in a web UI, and answers natural-language questions using dataset-grounded queries.

## Demo

- Backend API: [https://dodge-ai-io41.onrender.com](https://dodge-ai-io41.onrender.com)
- Frontend: [https://dodge-ai-tau.vercel.app/](https://dodge-ai-tau.vercel.app/)

## What The System Does

- Ingests SAP O2C-style datasets from multiple JSONL folders
- Loads them into a queryable relational store
- Builds graph relationships across orders, deliveries, billing documents, journal entries, payments, customers, products, and plants
- Visualizes those relationships in an interactive graph UI
- Supports natural-language querying through an LLM-backed interface
- Restricts queries to the dataset/domain with explicit guardrails

## Dataset Scope

The dataset models an Order-to-Cash flow with entities such as:

- Sales Orders
- Sales Order Items
- Deliveries
- Billing Documents
- Journal Entries
- Payments / Clearing
- Customers
- Products
- Plants

The most important business flow represented in the system is:

`Sales Order -> Delivery -> Billing Document -> Journal Entry -> Payment/Clearing`

## Architecture

The system is split into two layers:

### Backend

- Framework: FastAPI
- Storage: SQLite
- Main files:
  - [`backend/main.py`](D:\Codes\AI\dodge-ai\backend\main.py)
  - [`backend/db.py`](D:\Codes\AI\dodge-ai\backend\db.py)
  - [`backend/graph.py`](D:\Codes\AI\dodge-ai\backend\graph.py)
  - [`backend/llm.py`](D:\Codes\AI\dodge-ai\backend\llm.py)

Responsibilities:

- ingest JSONL data into SQLite
- expose graph APIs
- expose chat/query API
- run deterministic business queries for high-risk O2C questions
- use an LLM for broader SQL generation and answer formatting

### Frontend

- Framework: React + Vite
- Visualization: `react-force-graph-2d`
- Main files:
  - [`frontend/src/components/GraphView.jsx`](D:\Codes\AI\dodge-ai\frontend\src\components\GraphView.jsx)
  - [`frontend/src/components/ChatPanel.jsx`](D:\Codes\AI\dodge-ai\frontend\src\components\ChatPanel.jsx)
  - [`frontend/src/lib/api.js`](D:\Codes\AI\dodge-ai\frontend\src\lib\api.js)

Responsibilities:

- render the graph
- expand nodes and inspect metadata
- let users submit natural-language queries
- display grounded answers, SQL, and query results

## Graph Modeling

The graph is built from business entities rather than from raw file structure alone.

### Node Types

- sales_order
- sales_order_item
- customer
- product
- delivery
- delivery_item
- billing_document
- billing_item
- journal_entry
- payment
- plant

### Relationship Logic

The key relationships are inferred from business reference fields:

- Sales order item -> delivery item
  - `outbound_delivery_items.referenceSdDocument`
  - `outbound_delivery_items.referenceSdDocumentItem`
- Delivery item -> billing item
  - `billing_document_items.referenceSdDocument`
  - `billing_document_items.referenceSdDocumentItem`
- Billing document -> journal entry
  - `billing_document_headers.accountingDocument`
- Journal entry -> payment / clearing
  - `journal_entry_items.clearingAccountingDocument`

This structure makes it possible to support flow tracing, broken-flow detection, and graph exploration from any major entity.

## Database Choice

SQLite was chosen intentionally for this assignment.

### Why SQLite

- very fast to set up
- no server or infrastructure dependency
- easy to inspect locally
- works well with a moderate, fixed dataset
- ideal for deterministic SQL-backed answers in a short project timeline

### Tradeoff

SQLite is not the ideal long-term choice for high concurrency or larger multi-user production systems. If this project were extended further, PostgreSQL would be the natural next upgrade.

## LLM Query Strategy

The chat layer uses a hybrid strategy instead of relying on a single free-form LLM path.

### LLM Responsibilities

- interpret a user’s natural-language question
- generate SQL for exploratory analytical questions
- format query results into readable answers

### Deterministic Handlers

For the most important business-flow questions, deterministic query handlers are used instead of unconstrained SQL generation. This improves reliability for questions such as:

- products associated with the most billing documents
- trace the flow of a billing document
- delivered but not billed sales orders
- broken or incomplete flows
- cancelled billing documents
- billing clearing/payment status

### Why This Hybrid Approach

Pure NL-to-SQL is flexible but can be fragile for ERP-style joins, especially when item-level references and cancellation logic are involved. The hybrid design keeps broad coverage while making the most important assessment questions more reliable.

## Prompting Strategy

The LLM prompting is centered around a strict schema-aware system prompt in [`backend/llm.py`](D:\Codes\AI\dodge-ai\backend\llm.py).

The prompt includes:

- table and column descriptions
- known join patterns
- read-only SQL restrictions
- off-topic rejection behavior
- few-shot examples for representative dataset queries

The model is instructed to:

- stay within the SAP O2C dataset
- generate only `SELECT` / `WITH` queries
- avoid schema modifications
- return structured JSON

For answer formatting, a separate prompt converts SQL results into concise plain-text business answers.

## Guardrails

Guardrails are an explicit part of the design and a key evaluation criterion for this assignment.

Implemented guardrails include:

- rejecting off-topic prompts
- handling greetings and capability questions without generating SQL
- restricting generated queries to read-only SQL
- retrying SQL generation on query errors with database error feedback
- intercepting high-risk business questions with deterministic logic
- grounding answers in returned rows rather than unconstrained generation

If a question is unrelated, the system responds with:

`This system is designed to answer questions related to the provided SAP O2C dataset only.`

## Example Questions Supported

- Which products are associated with the highest number of billing documents?
- Trace the full flow of billing document 90504248
- Which sales orders have been delivered but not billed?
- Identify sales orders that have broken or incomplete flows
- Which billing documents are cancelled?
- What is the clearing status of billing document 90504248?
- Show the top customers by total order value

## API Endpoints

### Health / metadata

- `GET /api/health`
- `GET /api/stats`
- `GET /api/graph/meta`

### Graph exploration

- `GET /api/graph/overview`
- `GET /api/graph/search?q=...`
- `GET /api/graph/node/{node_type}/{node_id}`
- `GET /api/graph/flow/{billing_doc_id}`

### Chat

- `POST /api/chat`

Example body:

```json
{
  "question": "Trace the full flow of billing document 90504248"
}
```

## Local Setup

### Backend

Install dependencies:

```powershell
py -3.10 -m pip install -r backend/requirements.txt
```

Run the backend:

```powershell
py -3.10 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

Install dependencies:

```powershell
cd frontend
npm install
```

Run the frontend:

```powershell
npm run dev
```

Local frontend:

- [http://localhost:5173](http://localhost:5173)

Local backend:

- [http://localhost:8000/api/health](http://localhost:8000/api/health)

## Environment Variables

### Backend

Set these in `.env`:

```env
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.1-8b-instant
```

### Frontend

For production:

```env
VITE_API_BASE_URL=https://dodge-ai-io41.onrender.com
```

If `VITE_API_BASE_URL` is empty in local development, the Vite proxy forwards `/api` calls to the local backend.

## Deployment

### Backend

- Platform: Render
- Base URL: [https://dodge-ai-io41.onrender.com](https://dodge-ai-io41.onrender.com)

Suggested start command:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

### Frontend

- Platform: Vercel or Netlify
- Root directory: `frontend`
- Required frontend env var:

```env
VITE_API_BASE_URL=https://dodge-ai-io41.onrender.com
```

## Known Limitations

- broad question coverage is strong, but not literally unlimited
- some complex ERP semantic questions may still need more deterministic handling
- answer formatting for large result sets is intentionally concise
- SQLite is chosen for simplicity, not large-scale multi-user production workloads

## AI Coding Logs

This repository includes AI session artifacts used during development:

- [`AI_CODING_SESSION_SUMMARY.md`](D:\Codes\AI\dodge-ai\AI_CODING_SESSION_SUMMARY.md)
- [`AI_CHAT_TRANSCRIPT.md`](D:\Codes\AI\dodge-ai\AI_CHAT_TRANSCRIPT.md)

These files document:

- architecture decisions
- prompt and iteration patterns
- debugging workflow
- deployment/debugging iterations

## Submission Notes

This project was built to satisfy the assessment requirements:

- graph construction from fragmented ERP data
- graph visualization
- natural-language querying
- grounded answers from actual data
- domain guardrails
- AI-assisted development workflow with logs/transcripts
