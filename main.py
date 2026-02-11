import os
import sys
import psycopg # Binary driver we installed
from typing import Annotated, TypedDict, List
import operator
from dotenv import load_dotenv

# --- UPDATED IMPORTS FOR GROQ ---
from langchain_groq import ChatGroq

from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

# Import our mock database function
from orders_db import lookup_order

# 1. Load Environment Variables
load_dotenv()

# Verify API Key is present
if not os.getenv("GROQ_API_KEY"):
    print("Error: GROQ_API_KEY not found in .env file")
    sys.exit(1)

DB_URI = os.getenv("DB_URI")

# 2. Define Tools
@tool
def check_order_status(order_id: str):
    """
    Look up the status of an order by its ID (e.g., ORD-101).
    Returns the status, location, and notes.
    """
    print(f"   [Tool] Querying database for {order_id}...") 
    result = lookup_order(order_id)
    if result:
        return f"Order Found: {result}"
    return "Order ID not found in the database."

tools = [check_order_status]

# 3. Define State
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]

# 4. Setup Model with Tools (UPDATED)
# We use Llama3-8b via Groq. It supports tool calling natively.
llm = ChatGroq(model="llama-3.3-70b-versatile")
llm_with_tools = llm.bind_tools(tools)

# 5. Define Nodes
def chatbot_node(state: AgentState):
    """The node that calls the LLM."""
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

def should_continue(state: AgentState):
    """Decides if we need to run a tool or end the turn."""
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return END

# 6. Build the Graph
builder = StateGraph(AgentState)

builder.add_node("chatbot", chatbot_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "chatbot")
builder.add_conditional_edges("chatbot", should_continue)
builder.add_edge("tools", "chatbot")

# 7. The Execution Engine
def run_app():
    print("--- 1. Initializing Database Tables ---")
    # Setup Phase: Raw connection to create tables
    with psycopg.connect(DB_URI, autocommit=True) as conn:
        checkpointer = PostgresSaver(conn)
        checkpointer.setup()
    print("--- Database Setup Complete ---")

    print("\n--- 2. Starting Application (Powered by Groq) ---")
    # Runtime Phase: Connection Pool
    with ConnectionPool(conninfo=DB_URI) as pool:
        checkpointer = PostgresSaver(pool)
        
        # Compile the graph
        app = builder.compile(checkpointer=checkpointer)

        # --- SESSION 1 ---
        thread_id = "groq_session_01"
        config = {"configurable": {"thread_id": thread_id}}
        
        print(f"\n--- [Session ID: {thread_id}] User Starts Conversation ---")
        user_input = "Hi, can you check where ORD-101 is?"
        print(f"User: {user_input}")
        
        for event in app.stream({"messages": [HumanMessage(content=user_input)]}, config=config):
            for key, value in event.items():
                if key == "chatbot":
                    msg = value['messages'][-1]
                    if msg.tool_calls:
                        print(f"Agent: (Decided to call tool: {msg.tool_calls[0]['name']})")
                    else:
                        print(f"Agent: {msg.content}")
                elif key == "tools":
                    print(f"System: Tool execution completed.")

        # --- SESSION 2 (Persistence) ---
        print(f"\n--- [Session ID: {thread_id}] User Returns Later ---")
        user_input_2 = "Is there any note attached to it?" 
        print(f"User: {user_input_2}")

        for event in app.stream({"messages": [HumanMessage(content=user_input_2)]}, config=config):
            for key, value in event.items():
                if key == "chatbot":
                    print(f"Agent: {value['messages'][-1].content}")

if __name__ == "__main__":
    run_app()
