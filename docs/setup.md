# CommerceCortex Setup & Troubleshooting Guide

**CommerceCortex v3.0** can be executed in two modes:
1. **Web Dashboard & Control Room** (`server.py` + FastAPI on port 8000)
2. **Terminal CLI REPL** (`main.py`)

---

## 1. Prerequisites

### Local Execution:
- **Python**: 3.11 or higher
- **PostgreSQL**: 15 or higher (running on port 5432)

### Docker Execution:
- **Docker Engine**: 20.10+
- **Docker Compose**: v2.0+

---

## 2. Step-by-Step Local Setup

### Step 1: Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Configure `.env`:
```env
# Required
GROQ_API_KEY=gsk_your_groq_key_here
DB_URI=postgresql://cortex:cortex_secret@localhost:5432/commercecortex

# Optional — LLM Fallbacks
OPENROUTER_API_KEY=
GOOGLE_API_KEY=

# Optional — LLMOps Observability
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
TRACELOOP_API_KEY=
```

### Step 2: Virtual Environment & Dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Database Initialization
Ensure PostgreSQL is running, then populate tables and setup checkpointing:
```bash
python db/init_db.py
```

### Step 4: Run Web Dashboard & Control Room
```bash
uvicorn server:app --reload --port 8000
```
Open `http://localhost:8000` in your web browser!

---

## 3. Running with Docker Compose

```bash
# 1. Start PostgreSQL
docker-compose up -d db

# 2. Initialize database schema
docker-compose run app python db/init_db.py

# 3. Start web server app
docker-compose up -d app

# Access Web Control Room at http://localhost:8000
```

---

## 4. Running the LLMOps Evaluation Suite

Run the DeepEval & unit test benchmark suite:
```bash
PYTHONPATH=. ./venv/bin/pytest evals/test_agent_evals.py -v
```

---

## 5. Troubleshooting

- **`FATAL: password authentication failed`**:
  Ensure the password in `DB_URI` matches your PostgreSQL installation. In Docker, recreate the volume if credentials changed: `docker-compose down -v`.
- **`ModuleNotFoundError: No module named 'main'` during pytest**:
  Always set `PYTHONPATH=.` when running pytest from root directory.
- **`groq.AuthenticationError: 401 Invalid API Key`**:
  Verify `GROQ_API_KEY` is correctly set in `.env` and has active credits.
