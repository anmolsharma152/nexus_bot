# Nexus Bot: Stateful LangGraph Agent


## Docs

| Doc | Purpose |
|-----|---------|
| **[docs/STATUS.md](./docs/STATUS.md)** | Handoff status |
| [docs/setup.md](./docs/setup.md) | Setup |
| [AGENTS.md](./AGENTS.md) | Agent guidance |

A stateful autonomous agent demonstrating **persistence** and **tool calling** using LangGraph and PostgreSQL.

## Core Features
- **Stateful Memory:** Uses `PostgresSaver` checkpoints to persist conversation state across sessions (solving the "stateless LLM" problem).
- **Cyclic Graph:** Custom `StateGraph` workflow that loops between reasoning and tool execution.
- **SQL Tool Calling:** Autonomous routing to a PostgreSQL database to query order status.

## Tech Stack
- **Orchestration:** LangGraph, LangChain
- **Database:** PostgreSQL (psycopg3)
- **Environment:** Docker Support
