# CommerceCortex — Project Handoff & Status

| Field | Value |
|-------|-------|
| **As of** | 2026-08-03 |
| **Version** | v3.0.0 (Production Release) |
| **Product** | CommerceCortex — Stateful AI Operations Agent & Control Room |
| **Status** | Fully Implemented & Tested (Web App, HITL, LLMOps Observability) |

---

## Complete Feature Matrix

1. **Stateful LangGraph Agent**: PostgreSQL `PostgresSaver` session checkpointing across multi-turn interactions.
2. **5 SQL-Backed Tools**: Parameterized SQL queries for `check_order_status`, `list_customer_orders`, `check_return_status`, `initiate_return`, and `check_stock`.
3. **Human-in-the-Loop (HITL)**: `interrupt_before` on `initiate_return` requiring explicit operator approval/rejection.
4. **Web Dashboard & Control Room**: FastAPI server (`server.py`) serving visual chat UI and live PostgreSQL database tables (`http://localhost:8000`).
5. **3-Tier LLMOps Observability**: Integrated **OpenLLMetry (Traceloop OTel)**, **Langfuse**, and **DeepEval** test suite.
6. **Multi-Provider LLM Fallback Chain**: Groq (`llama-3.3-70b-versatile`) → OpenRouter → Google Gemini.

---

## Important File Paths

| File | Purpose |
|------|---------|
| [`server.py`](file:///home/anmol/Projects/commerce_cortex/server.py) | FastAPI Web Server & Control Room API |
| [`static/index.html`](file:///home/anmol/Projects/commerce_cortex/static/index.html) | Web App UI (Customer Chat + HITL Modal + Live DB Tables) |
| [`main.py`](file:///home/anmol/Projects/commerce_cortex/main.py) | Terminal REPL & LangGraph Agent builder |
| [`config.py`](file:///home/anmol/Projects/commerce_cortex/config.py) | Environment validation & LLM fallback factory |
| [`tools.py`](file:///home/anmol/Projects/commerce_cortex/tools.py) | 5 SQL-backed `@tool` functions |
| [`observability.py`](file:///home/anmol/Projects/commerce_cortex/observability.py) | OpenLLMetry & Langfuse tracer module |
| [`evals/test_agent_evals.py`](file:///home/anmol/Projects/commerce_cortex/evals/test_agent_evals.py) | DeepEval & pytest evaluation benchmark suite |
| [`db/schema.sql`](file:///home/anmol/Projects/commerce_cortex/db/schema.sql) | PostgreSQL schema definitions |
| [`db/seed.sql`](file:///home/anmol/Projects/commerce_cortex/db/seed.sql) | Idempotent seed data |
| [`db/init_db.py`](file:///home/anmol/Projects/commerce_cortex/db/init_db.py) | Database initialization script |
| [`docs/architecture.md`](file:///home/anmol/Projects/commerce_cortex/docs/architecture.md) | Technical architecture specifications & Mermaid diagrams |
| [`Dockerfile`](file:///home/anmol/Projects/commerce_cortex/Dockerfile) & [`docker-compose.yml`](file:///home/anmol/Projects/commerce_cortex/docker-compose.yml) | Containerization & orchestration |
