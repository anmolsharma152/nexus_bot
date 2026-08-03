"""CommerceCortex — 3-Tier LLMOps Observability Module.

Pillar 1: Langfuse — Full graph execution traces, prompt management, and session replays.
Pillar 2: OpenLLMetry (Traceloop) — OpenTelemetry (OTel) traces for latency, token counts, and DB spans.
Pillar 3: DeepEval — Continuous LLM & Tool evaluation benchmark suite.
"""

import os
from typing import List, Optional
from langchain_core.callbacks import BaseCallbackHandler
from config import logger


def init_openllmetry() -> bool:
    """Initialize OpenLLMetry (Traceloop) for OpenTelemetry tracing.

    Captures standard OTel spans for LLM calls, DB queries, and tool execution.
    Can export to Datadog, Jaeger, Grafana, or Traceloop Cloud.
    """
    traceloop_key = os.getenv("TRACELOOP_API_KEY")
    try:
        from traceloop.sdk import Traceloop

        if traceloop_key:
            Traceloop.init(
                app_name="commerce-cortex",
                api_key=traceloop_key,
                disable_batch=False,
            )
            logger.info("OpenLLMetry (Traceloop) OTel tracing initialized successfully.")
            return True
        else:
            # Local OTel tracing initialization without API key (prints/exports locally if configured)
            Traceloop.init(
                app_name="commerce-cortex",
                disable_batch=True,
            )
            logger.info("OpenLLMetry initialized in local/offline mode (TRACELOOP_API_KEY not set).")
            return True
    except Exception as e:
        logger.warning(f"Could not initialize OpenLLMetry (Traceloop): {e}")
        return False


def get_langfuse_handler() -> Optional[BaseCallbackHandler]:
    """Get Langfuse CallbackHandler for LangGraph / LangChain execution tracing.

    Renders visual step-by-step traces, prompt histories, token costs, and HITL approvals.
    """
    pk = os.getenv("LANGFUSE_PUBLIC_KEY")
    sk = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    if not (pk and sk):
        logger.debug("Langfuse keys not set (LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY). Tracing skipped.")
        return None

    try:
        from langfuse.callback import CallbackHandler

        handler = CallbackHandler(
            public_key=pk,
            secret_key=sk,
            host=host,
        )
        logger.info(f"Langfuse tracer initialized for host: {host}")
        return handler
    except Exception as e:
        logger.warning(f"Could not initialize Langfuse handler: {e}")
        return None


def get_observability_callbacks() -> List[BaseCallbackHandler]:
    """Get active LLMOps callback handlers for LangGraph stream/invoke config."""
    callbacks = []
    lf_handler = get_langfuse_handler()
    if lf_handler:
        callbacks.append(lf_handler)
    return callbacks
