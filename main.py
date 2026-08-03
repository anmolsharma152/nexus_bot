"""CommerceCortex — Stateful AI Operations Agent for E-Commerce."""
import uuid
from typing import Annotated, TypedDict
import operator

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

from config import APP_NAME, DB_URI, SYSTEM_PROMPT, build_llm, logger
from tools import (
    check_order_status, list_customer_orders, check_return_status,
    initiate_return, check_stock, set_pool
)
from observability import init_openllmetry, get_observability_callbacks

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]

order_tools = [check_order_status, list_customer_orders, check_return_status, check_stock]
return_tools = [initiate_return]

all_tools = order_tools + return_tools
llm = build_llm()
llm_with_tools = llm.bind_tools(all_tools)

def chatbot_node(state: AgentState):
    messages = state["messages"]
    
    if len(messages) > 20:
        messages = messages[-20:]
        
    sys_msg = SystemMessage(content=SYSTEM_PROMPT)
    filtered_messages = [m for m in messages if not isinstance(m, SystemMessage)]
    
    invoke_msgs = [sys_msg] + filtered_messages
    response = llm_with_tools.invoke(invoke_msgs)
    return {"messages": [response]}

def should_continue(state: AgentState):
    last = state["messages"][-1]
    if not last.tool_calls:
        return END
    for tc in last.tool_calls:
        if tc["name"] == "initiate_return":
            return "return_tools"
    return "tools"

def build_graph(checkpointer):
    builder = StateGraph(AgentState)
    builder.add_node("agent", chatbot_node)
    builder.add_node("tools", ToolNode(order_tools))
    builder.add_node("return_tools", ToolNode(return_tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", should_continue, ["tools", "return_tools", END])
    builder.add_edge("tools", "agent")
    builder.add_edge("return_tools", "agent")

    app = builder.compile(checkpointer=checkpointer, interrupt_before=["return_tools"])
    return app

def run_repl(app):
    print(f"\n\033[1;36m=== Welcome to {APP_NAME} ===\033[0m")
    thread_id = uuid.uuid4().hex[:8]
    
    callbacks = get_observability_callbacks()
    config = {
        "configurable": {"thread_id": thread_id},
        "callbacks": callbacks
    }
    
    print(f"\033[90mSession started. Thread ID: {thread_id}\033[0m")
    print("Commands: /new (new thread), /thread (show ID), /quit (exit)\n")
    
    while True:
        try:
            user_input = input("\033[1;32mYou:\033[0m ")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting...")
            break
            
        if user_input.strip().lower() in ["/quit", "/exit"]:
            print("Goodbye!")
            break
        elif user_input.strip().lower() == "/new":
            thread_id = uuid.uuid4().hex[:8]
            config = {
                "configurable": {"thread_id": thread_id},
                "callbacks": callbacks
            }
            print(f"\033[90mNew session started. Thread ID: {thread_id}\033[0m\n")
            continue
        elif user_input.strip().lower() == "/thread":
            print(f"\033[90mCurrent Thread ID: {thread_id}\033[0m\n")
            continue
        elif not user_input.strip():
            continue

        events = app.stream(
            {"messages": [("user", user_input)]},
            config,
            stream_mode="values"
        )
        
        last_message = None
        for event in events:
            messages = event.get("messages", [])
            if messages:
                last_msg = messages[-1]
                if isinstance(last_msg, AIMessage):
                    if last_msg.content and last_msg != last_message:
                        print(f"\033[1;34mAgent:\033[0m {last_msg.content}")
                last_message = last_msg

        state = app.get_state(config)
        if state.next and "return_tools" in state.next:
            last_msg = state.values["messages"][-1]
            if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
                return_call = next((tc for tc in last_msg.tool_calls if tc["name"] == "initiate_return"), None)
                if return_call:
                    args = return_call["args"]
                    print(f"\n\033[1;33m⚠️  Pending action: Initiate Return\033[0m")
                    print(f"\033[90mOrder ID: {args.get('order_id')} | Reason: {args.get('reason')}\033[0m")
                    
                    approve = input("⚠️  Approve this return? (y/n): ").strip().lower()
                    if approve == 'y':
                        print("\033[90mAction approved. Resuming...\033[0m")
                        events = app.stream(None, config, stream_mode="values")
                        for event in events:
                            messages = event.get("messages", [])
                            if messages:
                                last_msg = messages[-1]
                                if isinstance(last_msg, AIMessage) and last_msg.content and last_msg != last_message:
                                    print(f"\033[1;34mAgent:\033[0m {last_msg.content}")
                                last_message = last_msg
                    else:
                        print("\033[90mAction rejected.\033[0m")
                        app.update_state(
                            config,
                            {"messages": [ToolMessage(
                                tool_call_id=return_call["id"],
                                name="initiate_return",
                                content="Error: Human operator rejected the return request."
                            )]},
                            as_node="return_tools"
                        )
                        events = app.stream(None, config, stream_mode="values")
                        for event in events:
                            messages = event.get("messages", [])
                            if messages:
                                last_msg = messages[-1]
                                if isinstance(last_msg, AIMessage) and last_msg.content and last_msg != last_message:
                                    print(f"\033[1;34mAgent:\033[0m {last_msg.content}")
                                last_message = last_msg

def main():
    # 1. Initialize OpenLLMetry (Traceloop OTel tracing)
    init_openllmetry()
    
    # 2. Database connection & checkpointer setup
    pool = ConnectionPool(conninfo=DB_URI)
    set_pool(pool)
    
    checkpointer = PostgresSaver(pool)
    checkpointer.setup()
    app = build_graph(checkpointer)
    
    try:
        run_repl(app)
    finally:
        pool.close()

if __name__ == "__main__":
    main()
