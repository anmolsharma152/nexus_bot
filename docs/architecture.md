# CommerceCortex — System Architecture & Technical Specifications

**CommerceCortex v3.0** is an enterprise-grade, stateful AI operations agent for e-commerce, powered by **LangGraph**, **PostgreSQL**, and a **3-Tier LLMOps Observability Stack**.

---

## 1. System Overview Architecture

```mermaid
graph TD
    subgraph Client Layer
        User([Customer / Operator])
        WebUI[Web App & Control Room <br/> static/index.html & app.js]
        REPL[CLI Terminal REPL <br/> main.py]
    end

    subgraph API & Gateway Layer
        FastAPI[FastAPI Web Server <br/> server.py]
        REST[REST Endpoints <br/> /api/orders, /api/returns, /api/inventory]
        ChatAPI[Chat & HITL Endpoints <br/> /api/chat, /api/chat/hitl]
    end

    subgraph Core Agentic Loop (LangGraph)
        Agent[Chatbot Agent Node <br/> LLM with Fallback Chain]
        Router{should_continue}
        OrderTools[ToolNode <br/> check_order_status <br/> list_customer_orders <br/> check_return_status <br/> check_stock]
        ReturnTools[return_tools Node <br/> interrupt_before <br/> initiate_return]
    end

    subgraph Data & Persistence Layer
        Checkpointer[PostgresSaver <br/> State & Session Checkpoints]
        Postgres[(PostgreSQL 16 <br/> orders, returns, inventory)]
    end

    subgraph 3-Tier LLMOps Observability
        OpenLLMetry[OpenLLMetry / Traceloop <br/> OpenTelemetry Latency & Spans]
        Langfuse[Langfuse Tracer <br/> Execution Tree & Token Costs]
        DeepEval[DeepEval Framework <br/> Tool Choice & Faithfulness Benchmark]
    end

    User --> WebUI
    User --> REPL
    WebUI --> FastAPI
    FastAPI --> REST
    FastAPI --> ChatAPI
    ChatAPI --> Agent
    REPL --> Agent

    Agent --> Router
    Router -- "Normal Ops" --> OrderTools
    Router -- "Initiate Return" --> ReturnTools
    OrderTools --> Agent
    ReturnTools --> Agent

    Agent -.-> Checkpointer
    Checkpointer --> Postgres
    OrderTools --> Postgres
    ReturnTools --> Postgres

    Agent -.-> OpenLLMetry
    Agent -.-> Langfuse
    Agent -.-> DeepEval
```

---

## 2. LangGraph State Machine & Cyclic Loop

CommerceCortex manages complex multi-turn conversations using a cyclic state machine:

```mermaid
stateDiagram-v2
    [*] --> START
    START --> AgentNode : User Input + System Prompt
    
    state AgentNode {
        [*] --> MessageTrimming : Keep last 20 messages
        MessageTrimming --> LLMInvocation : Invoke LLM with 5 Tools
        LLMInvocation --> EvaluateResponse
    }
    
    EvaluateResponse --> ToolNode : tool_calls present (check_order, check_stock, etc.)
    EvaluateResponse --> ReturnToolsNode : tool_calls present (initiate_return)
    EvaluateResponse --> END : No tool call (Final Reply)
    
    state ReturnToolsNode {
        [*] --> HITLInterrupt : State paused via interrupt_before
        HITLInterrupt --> HumanApprovalCheck
        HumanApprovalCheck --> ExecuteReturn : Operator Approved (y)
        HumanApprovalCheck --> InjectErrorMsg : Operator Rejected (n)
    }
    
    ToolNode --> AgentNode
    ExecuteReturn --> AgentNode
    InjectErrorMsg --> AgentNode
```

---

## 3. Database Schema (PostgreSQL 16)

```mermaid
erdiagram
    orders ||--o{ returns : "has return request"
    
    orders {
        varchar order_id PK "ORD-XXX format"
        varchar customer_id "CUST-XXX format"
        varchar item "Product Name"
        varchar status "Processing, Shipped, In Transit, Delivered, Cancelled"
        varchar location "Current Hub or Warehouse"
        text notes "Delivery instructions"
        timestamptz created_at
    }

    returns {
        varchar return_id PK "RET-XXX format"
        varchar order_id FK "References orders(order_id)"
        varchar reason "Reason for return"
        varchar status "Pending, Approved, Rejected, Completed"
        boolean escalated "Escalation status flag"
        text notes
        timestamptz created_at
    }

    inventory {
        varchar item_name PK "Product Title"
        varchar sku UK "Stock Keeping Unit"
        integer stock_qty "Available quantity"
        varchar warehouse "Warehouse Location"
        varchar restock_eta "Estimated restock date"
    }
```

---

## 4. 3-Tier LLMOps Observability Stack

1. **Pillar 1: Execution Tracing (Langfuse)**
   - Visualizes full execution tree for each user prompt.
   - Measures token consumption and tracks costs per session thread.
2. **Pillar 2: OpenTelemetry Spans (OpenLLMetry / Traceloop)**
   - Instruments LangChain/LangGraph and database queries.
   - Exports standard OTel traces for APM monitoring (Datadog/Jaeger/Grafana).
3. **Pillar 3: Continuous Agent Evaluation (DeepEval)**
   - Automated benchmark suite in `evals/test_agent_evals.py`.
   - Verifies tool selection accuracy, faithfulness to SQL data, and HITL safety bounds.
