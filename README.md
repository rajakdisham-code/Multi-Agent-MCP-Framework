#  Multi-Agent MCP Framework

A modular **Multi-Agent AI Framework** built with **FastAPI**, **React**, and the **Model Context Protocol (MCP)**. The system demonstrates how specialized AI agents can collaborate through an orchestrator to solve user queries by delegating tasks to appropriate tools and agents.

---

## Project Overview

The Multi-Agent MCP Framework is a proof-of-concept implementation of an AI orchestration platform where multiple specialized agents work together to process user requests.

Instead of relying on a single AI model, the framework routes tasks to dedicated agents such as:

-  Planner Agent
-  Research Agent
-  Coding Agent
-  Math Agent
-  Reviewer Agent

An orchestrator coordinates these agents, invokes MCP tools when required, stores execution history, and returns the final response through an interactive dashboard.

---

#  Features

###  Multi-Agent Architecture

- Planner Agent
- Research Agent
- Coding Agent
- Math Agent
- Reviewer Agent

---

###  Intelligent Task Planning

- Breaks user prompts into executable tasks
- Routes work to the appropriate agent
- Supports sequential agent execution

---

###  MCP Tool Integration

Current MCP tools include:

- Calculator Tool
- Search Tool
- Time Tool
- Memory Tool

The framework is designed so additional MCP tools can be plugged in easily.

---

###  Interactive Dashboard

Built using React.

Dashboard contains:

- Agent Ecosystem
- Workspace & Execution
- MCP Tools
- Workflow
- Execution Timeline
- Execution Results
- Execution Memory

---

###  Execution Memory

Stores previous executions and displays them inside the dashboard.

---

###  REST API

Backend APIs expose:

- Chat
- Planning
- Execute
- Agents
- Tools
- Memory

---

#  Architecture

```
                        User Prompt
                             │
                             ▼
                    React Dashboard
                             │
                             ▼
                     FastAPI Backend
                             │
                  ┌──────────┴──────────┐
                  │                     │
                  ▼                     ▼
            Planner Agent        Orchestrator
                  │
      ┌───────────┼────────────┐
      ▼           ▼            ▼
 Research     Coding       Math Agent
   Agent       Agent
      │
      ▼
 Reviewer Agent
      │
      ▼
  Final Response
```

---

#  Project Structure

```
multi-agent-mcp/
│
├── backend/
│   ├── agents/
│   ├── orchestrator/
│   ├── memory/
│   ├── tools/
│   ├── mcp/
│   ├── llm/
│   ├── config/
│   ├── api/
│   ├── utils/
│   ├── tests/
│   ├── app.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── App.jsx
│   │   └── main.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

---

#  Tech Stack

## Frontend

- React
- Vite
- Axios
- CSS
- Lucide React Icons

---

## Backend

- Python
- FastAPI
- Pydantic
- MCP (Model Context Protocol)

---

## AI Components

- Multi-Agent Architecture
- Agent Registry
- Task Orchestrator
- Execution Memory

---

#  Installation

## Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/multi-agent-mcp.git

cd multi-agent-mcp
```

---

## Backend Setup

```bash
cd backend

python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt

python app.py
```

or

```bash
uvicorn app:app --reload
```

---

## Frontend Setup

```bash
cd frontend

npm install

npm run dev
```

---

#  API Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | / | Home |
| GET | /health | Health Check |
| POST | /chat | Chat with Research Agent |
| POST | /plan | Generate Execution Plan |
| POST | /execute | Execute Workflow |
| GET | /agents | List Registered Agents |
| GET | /tools | List MCP Tools |
| GET | /memory | Retrieve Execution Memory |
| DELETE | /memory | Clear Memory |

---

# Dashboard Preview

## Main Dashboard

*(Add Screenshot Here)*

```
docs/dashboard.png
```

---

## Execution Workflow

*(Add Screenshot Here)*

```
docs/workflow.png
```

---

## Results Panel

*(Add Screenshot Here)*

```
docs/results.png
```

---

#  Workflow

```
User Query
     │
     ▼
Planner Agent
     │
     ▼
Task Planning
     │
     ▼
Agent Routing
     │
     ▼
Tool Execution
     │
     ▼
Memory Update
     │
     ▼
Final Result
```

---

#  Current Capabilities

- Multi-agent orchestration
- Agent registry
- Planner agent
- Research agent
- Coding agent
- Math agent
- Reviewer agent
- MCP tool integration
- REST APIs
- React dashboard
- Execution memory
- Workflow visualization

---

#  Future Improvements

- Streaming responses
- Docker support
- Authentication
- Real-time execution timeline
- LangGraph integration
- Vector database memory
- LLM provider abstraction
- Agent collaboration improvements
- Deployment on Render/Vercel

---

#  Author

**Hitesh Rajak**

B.Tech, Environmental Science & Engineering  
Indian Institute of Technology Bombay (IIT Bombay)

GitHub: https://github.com/rajakdisham-code

---

