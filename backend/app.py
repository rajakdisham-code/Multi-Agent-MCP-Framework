import asyncio
import json
import threading

from fastapi import FastAPI, Header, HTTPException
from sse_starlette import EventSourceResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agents import registry
from agents.planner_agent import PlannerAgent
from orchestrator.orchestrator import Orchestrator
from mcp_layer.client import mcp_client
from memory.store import agent_memory


planner = PlannerAgent()
orchestrator = Orchestrator()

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
    message: str = Field(min_length=1, max_length=4000)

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
def execute(req: ChatRequest, x_session_id: str = Header("default")):
    try:
        return orchestrator.execute(req.message, x_session_id)
    except Exception as exc:
        raise HTTPException(502, f"Orchestration failed: {type(exc).__name__}")


@app.post("/execute/stream")
async def execute_stream(req: ChatRequest, x_session_id: str = Header("default")):

    async def events():
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        cancelled = threading.Event()

        def emit(event, data):
            item = {"event": event, "data": json.dumps(data)}
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def work():
            try:
                orchestrator.execute(req.message, x_session_id, emit, cancelled)
                emit("done", {})
            except Exception as exc:
                emit("error", {"message": f"Orchestration failed: {type(exc).__name__}"})

        loop.run_in_executor(None, work)
        try:
            while True:
                item = await queue.get()
                yield item
                if item["event"] in ("done", "error"):
                    break
        finally:
            cancelled.set()  # on disconnect, steps not yet started are skipped

    return EventSourceResponse(events())


@app.get("/mcp/status")
def mcp_status():
    return mcp_client.status()


@app.get("/tools")
def get_tools():
    return mcp_client.tools


@app.get("/memory")
def get_memory(x_session_id: str = Header("default")):
    return agent_memory.get_history(x_session_id)


@app.delete("/memory")
def clear_memory(x_session_id: str = Header("default")):
    agent_memory.clear(x_session_id)
    orchestrator.memory.clear(x_session_id)

    return {
        "message": "Memory Cleared"
    }