# AI Coding Session Summary

This file summarizes how AI tools were used while building the SAP O2C Graph Intelligence assignment.

## Tools Used

- Codex / AI coding assistant in a terminal-based workflow
- AI assistance was used for:
  - architecture refinement
  - backend and frontend scaffolding
  - data modeling and relationship design
  - debugging local vs production issues
  - deployment preparation

## How AI Was Used

AI was used as a collaborative coding assistant rather than as an autonomous builder. The workflow was:

1. Define the problem and dataset structure.
2. Validate business flow assumptions in the SAP Order-to-Cash data.
3. Refine the system design to prioritize correctness over generic graph tooling.
4. Implement the project incrementally:
   - ingestion
   - normalization
   - canonical entities
   - relationships
   - query layer
   - chat layer
   - frontend graph/chat integration
5. Debug issues in local development and deployment.

AI-generated suggestions were reviewed and adapted during implementation rather than copied blindly.

## Key Prompt / Workflow Patterns

The main prompt patterns used during development were:

- Understand the ERP/O2C process deeply before coding
- Validate assumptions from the dataset rather than relying on generic SAP knowledge
- Keep the implementation simple and practical for a short project
- Build deterministic data/query layers first, then put LLM orchestration on top
- Avoid letting the LLM access data directly
- Add fallbacks and guardrails for chat behavior
- Fix environment-specific issues without overengineering

Examples of concrete tasks where AI was used:

- Designing a layered architecture:
  - raw data -> normalized records -> canonical entities -> relationships -> query layer -> LLM/chat layer
- Identifying correct joins:
  - sales order item -> delivery item
  - delivery item -> billing item
  - billing document -> accounting document
  - accounting document -> clearing/payment
- Creating deterministic query functions and process states
- Adding frontend API base URL handling for deployment
- Fixing local vs Render import/runtime mismatches
- Improving chat guardrails for greetings, small talk, and off-topic prompts

## Architecture / Iteration Summary

The implementation evolved through several AI-assisted iterations:

### 1. Problem understanding

AI was first used to validate the business process represented by the dataset and identify missing assumptions, especially:

- item-level joins vs header-level joins
- the accounting layer between billing and payment
- cancellation handling
- the need for deterministic answers grounded in source data

### 2. Initial architecture refinement

The original idea was a generic in-memory graph. AI feedback helped refine this into a more reliable architecture:

- canonical relational/process model first
- graph exploration on top
- deterministic query functions
- LLM only for intent interpretation and answer phrasing

### 3. Backend foundation

AI assisted with:

- backend project structure
- JSONL ingestion
- normalization strategy
- canonical entity mapping
- relationship builders
- process-state derivation
- query APIs

### 4. Chat/LLM design

AI was used to keep the LLM layer narrow and controlled:

- classify question intent
- generate SQL or route to the right deterministic logic
- keep answers grounded in actual query results
- add fallback behavior when LLM services fail
- add guardrails for off-topic and casual prompts

### 5. Frontend and deployment

AI assisted with:

- connecting the React frontend to backend APIs
- adding configurable API base URL support
- preparing Render + Vercel deployment
- debugging local/prod mismatches

## Debugging / Iteration Examples

Some notable AI-assisted debugging steps:

### Local backend startup issue

Problem:

- local backend failed with Python import errors depending on how `uvicorn` was started

What AI helped identify:

- local and production were running the app in different import modes
- relative imports vs standalone imports caused the mismatch

Fix:

- updated backend imports to support both package-style local startup and standalone Render startup

### Frontend graph and chat both failing locally

Problem:

- graph showed no nodes
- chat returned generic error

What AI helped identify:

- both failures were symptoms of the backend not starting locally
- frontend API wiring was fine; backend process startup was the real issue

Fix:

- corrected backend import strategy
- verified local backend health and restored frontend functionality

### Chat returning poor responses for small talk

Problem:

- prompts like "Very good" or "what can you do" triggered random SQL outputs or model errors

Fix:

- added local guardrails and capability responses before LLM/SQL generation

### Production LLM quota/provider issues

Problem:

- OpenAI quota errors blocked chat

Fix:

- switched to Groq API integration
- improved failure handling so chat degrades gracefully

## LLM Guardrails / Safety Strategy

AI was also used to help define and implement guardrails:

- restrict the assistant to SAP O2C dataset questions
- reject unrelated/general questions
- prevent non-read SQL
- keep answers grounded in SQL results
- use fallback behavior when the LLM is unavailable
- avoid surfacing raw provider errors directly to users when possible

## Final Note

AI was used heavily for acceleration, design critique, and debugging, but the final system was built through iterative review, testing, and adjustment. The project was developed incrementally with a focus on correctness, traceability, and practical delivery within a short time window.
