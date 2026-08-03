"""CommerceCortex — FastAPI Web Server & API Gateway.

Provides REST & streaming endpoints for the Web Dashboard:
- Customer Chat interface with real-time agent responses
- Interactive Human-in-the-Loop (HITL) approval endpoints for return requests
- Live PostgreSQL Operations Control Room (Orders, Returns, Inventory)
- OpenLLMetry & Langfuse observability integrations
"""

import uuid
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AIMessage, ToolMessage

from config import APP_NAME, DB_URI, logger
from tools import set_pool
from main import build_graph
from observability import init_openllmetry, get_observability_callbacks

# --- FastAPI App Setup ---
app = FastAPI(
    title="CommerceCortex Operations API",
    description="Stateful AI Agent & E-Commerce Control Room",
    version="3.0.0"
)

# Shared global state
db_pool: Optional[ConnectionPool] = None
graph_app = None


@app.on_event("startup")
def startup_event():
    global db_pool, graph_app
    logger.info("Initializing CommerceCortex Web Server...")
    
    # 1. Initialize OpenLLMetry OTel tracing
    init_openllmetry()
    
    # 2. Setup PostgreSQL connection pool
    db_pool = ConnectionPool(conninfo=DB_URI)
    set_pool(db_pool)
    
    # 3. Setup LangGraph PostgresSaver checkpointer
    checkpointer = PostgresSaver(db_pool)
    checkpointer.setup()
    
    # 4. Compile the agent graph
    graph_app = build_graph(checkpointer)
    logger.info("CommerceCortex Web Server started successfully!")


@app.on_event("shutdown")
def shutdown_event():
    global db_pool
    if db_pool:
        db_pool.close()
        logger.info("Database connection pool closed.")


# --- Request Models ---
class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None

class HITLApprovalRequest(BaseModel):
    thread_id: str
    approve: bool


# --- API Routes: Operations Control Room Data ---
@app.get("/api/orders")
def get_orders():
    """Fetch live orders from PostgreSQL database."""
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database pool not initialized")
    with db_pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT * FROM orders ORDER BY created_at DESC")
            return cur.fetchall()


@app.get("/api/returns")
def get_returns():
    """Fetch live return requests from PostgreSQL database."""
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database pool not initialized")
    with db_pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """SELECT r.return_id, r.order_id, o.item, r.reason, r.status, r.escalated, r.created_at
                   FROM returns r
                   JOIN orders o ON r.order_id = o.order_id
                   ORDER BY r.created_at DESC"""
            )
            return cur.fetchall()


@app.get("/api/inventory")
def get_inventory():
    """Fetch live inventory stock levels from PostgreSQL database."""
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database pool not initialized")
    with db_pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT * FROM inventory ORDER BY item_name ASC")
            return cur.fetchall()


# --- API Routes: Customer Chat & Agent Execution ---
@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    """Process customer prompt through the LangGraph agent."""
    if not graph_app:
        raise HTTPException(status_code=500, detail="Agent graph not initialized")
    
    thread_id = req.thread_id or uuid.uuid4().hex[:8]
    callbacks = get_observability_callbacks()
    config = {
        "configurable": {"thread_id": thread_id},
        "callbacks": callbacks
    }
    
    # Stream events through graph
    events = graph_app.stream(
        {"messages": [("user", req.message)]},
        config,
        stream_mode="values"
    )
    
    agent_responses = []
    for event in events:
        messages = event.get("messages", [])
        if messages:
            last_msg = messages[-1]
            if isinstance(last_msg, AIMessage) and last_msg.content:
                agent_responses.append(last_msg.content)
    
    # Check if graph hit a HITL interrupt_before on return_tools
    state = graph_app.get_state(config)
    interrupted = False
    pending_tool_call = None
    
    if state.next and "return_tools" in state.next:
        interrupted = True
        last_msg = state.values["messages"][-1]
        if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
            return_call = next((tc for tc in last_msg.tool_calls if tc["name"] == "initiate_return"), None)
            if return_call:
                pending_tool_call = {
                    "tool": return_call["name"],
                    "order_id": return_call["args"].get("order_id"),
                    "reason": return_call["args"].get("reason"),
                    "tool_call_id": return_call["id"]
                }
    
    final_reply = agent_responses[-1] if agent_responses else "Processing complete."
    
    return {
        "thread_id": thread_id,
        "reply": final_reply,
        "interrupted": interrupted,
        "pending_action": pending_tool_call
    }


@app.post("/api/chat/hitl")
def hitl_approval_endpoint(req: HITLApprovalRequest):
    """Handle Human-in-the-Loop approval/rejection for return execution."""
    if not graph_app:
        raise HTTPException(status_code=500, detail="Agent graph not initialized")
    
    callbacks = get_observability_callbacks()
    config = {
        "configurable": {"thread_id": req.thread_id},
        "callbacks": callbacks
    }
    
    state = graph_app.get_state(config)
    if not (state.next and "return_tools" in state.next):
        raise HTTPException(status_code=400, detail="No pending HITL action for this thread ID")
    
    last_msg = state.values["messages"][-1]
    return_call = next((tc for tc in last_msg.tool_calls if tc["name"] == "initiate_return"), None)
    
    if req.approve:
        logger.info(f"HITL Approved return request for thread {req.thread_id}")
        events = graph_app.stream(None, config, stream_mode="values")
    else:
        logger.info(f"HITL Rejected return request for thread {req.thread_id}")
        graph_app.update_state(
            config,
            {"messages": [ToolMessage(
                tool_call_id=return_call["id"] if return_call else "call_rejected",
                name="initiate_return",
                content="Error: Human operator rejected the return request."
            )]},
            as_node="return_tools"
        )
        events = graph_app.stream(None, config, stream_mode="values")
    
    agent_responses = []
    for event in events:
        messages = event.get("messages", [])
        if messages:
            last_msg = messages[-1]
            if isinstance(last_msg, AIMessage) and last_msg.content:
                agent_responses.append(last_msg.content)
    
    final_reply = agent_responses[-1] if agent_responses else ("Return approved & processed." if req.approve else "Return request rejected.")
    
    return {
        "thread_id": req.thread_id,
        "reply": final_reply,
        "status": "approved" if req.approve else "rejected"
    }


# Serve static web frontend files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def serve_index():
    """Serve main Web Chat & Dashboard UI."""
    return FileResponse("static/index.html")
