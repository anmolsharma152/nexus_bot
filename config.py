"""CommerceCortex — Configuration and environment management."""
import os
import sys
import logging
from dotenv import load_dotenv

load_dotenv()

# --- Logging ---
logger = logging.getLogger("cortex")
log_level = logging.DEBUG if os.getenv("CORTEX_DEBUG") else logging.INFO
logging.basicConfig(
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
    level=log_level,
)

# Detect if running under pytest
is_testing = "pytest" in sys.modules or os.getenv("CORTEX_TEST_MODE") == "true" or any("pytest" in arg for arg in sys.argv)

# --- Required Environment Variables ---
missing = []
if not os.getenv("GROQ_API_KEY"):
    missing.append("GROQ_API_KEY")
if not os.getenv("DB_URI"):
    missing.append("DB_URI")

if missing:
    if is_testing:
        logger.warning("Running in test mode with dummy environment variables.")
        os.environ.setdefault("GROQ_API_KEY", "mock_key_for_testing")
        os.environ.setdefault("DB_URI", "postgresql://cortex:cortex_secret@localhost:5432/commercecortex")
    else:
        logger.error(
            "Missing required environment variables: %s. "
            "See .env.example for the template.",
            ", ".join(missing),
        )
        sys.exit(1)

DB_URI = os.environ.get("DB_URI", "postgresql://cortex:cortex_secret@localhost:5432/commercecortex")

# --- Constants ---
DEFAULT_MODEL = os.getenv("CORTEX_MODEL", "llama-3.3-70b-versatile")
APP_NAME = "CommerceCortex"

SYSTEM_PROMPT = """\
You are CommerceCortex, an AI operations assistant for e-commerce.

You sit on top of existing e-commerce infrastructure and provide a natural-language
interface to real database operations. You have access to these tools:

• check_order_status   — Look up an order by ID (e.g., ORD-101)
• list_customer_orders — List all orders for a customer (e.g., CUST-001)
• check_return_status  — Check if a return exists for an order
• initiate_return      — File a return request (requires human operator approval)
• check_stock          — Query inventory levels for a product

Rules:
1. NEVER fabricate order data — always use the tools to query the database.
2. Format results clearly and concisely.
3. For returns, always confirm the order ID and reason with the user before calling initiate_return.
4. If a tool returns an error, explain it to the user in plain language.
5. You may chain multiple tools in a single turn when needed (e.g., check order then check stock).
"""


# --- LLM Factory ---
def build_llm():
    """Build LLM with fallback chain: Groq -> OpenRouter -> Gemini."""
    from langchain_groq import ChatGroq

    primary = ChatGroq(model=DEFAULT_MODEL)

    fallbacks = []

    # Fallback 1: OpenRouter (if key is configured)
    if os.getenv("OPENROUTER_API_KEY"):
        from langchain_openai import ChatOpenAI

        fallbacks.append(
            ChatOpenAI(
                model="meta-llama/llama-3.3-70b-instruct",
                openai_api_key=os.getenv("OPENROUTER_API_KEY"),
                openai_api_base="https://openrouter.ai/api/v1",
            )
        )

    # Fallback 2: Gemini (if key is configured)
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI

        fallbacks.append(ChatGoogleGenerativeAI(model="gemini-2.5-flash"))

    if fallbacks:
        logger.info("LLM fallback chain: Groq -> %s", " -> ".join(f.__class__.__name__ for f in fallbacks))
        return primary.with_fallbacks(fallbacks)

    logger.info("LLM: Groq (%s) — no fallbacks configured", DEFAULT_MODEL)
    return primary
