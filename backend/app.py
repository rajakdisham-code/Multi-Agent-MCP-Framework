from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents import registry
from agents.planner_agent import PlannerAgent
from orchestrator.orchestrator import Orchestrator
from mcp.client import MCPClient
from tools import registry as tool_registry
from memory.store import agent_memory


planner = PlannerAgent()
orchestrator = Orchestrator()

mcp_client = MCPClient()
mcp_client.connect()

app = FastAPI(
    title="Multi-Agent MCP Framework",
    version="0.1.0",
)

# -------------------- CORS --------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------- Models --------------------

class ChatRequest(BaseModel):
    message: str

# -------------------- Routes --------------------

@app.get("/")
def home():
    return {
        "message": "Multi-Agent MCP Framework Running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.post("/chat")
def chat(req: ChatRequest):
    research_agent = registry.get("Research Agent")
    answer = research_agent.execute(req.message)

    return {
        "response": answer
    }


@app.post("/plan")
def create_plan(req: ChatRequest):
    plan = planner.execute(req.message)

    return {
        "plan": plan
    }


@app.get("/agents")
def get_agents():
    return registry.list_agents()


@app.post("/execute")
def execute(req: ChatRequest):
    result = orchestrator.execute(req.message)
    return result


@app.get("/mcp/status")
def mcp_status():
    return mcp_client.status()


@app.get("/tools")
def get_tools():
    return tool_registry.list_tools()


@app.get("/memory")
def get_memory():
    return agent_memory.get_history()


@app.delete("/memory")
def clear_memory():
    agent_memory.clear()

    return {
        "message": "Memory Cleared"
    }