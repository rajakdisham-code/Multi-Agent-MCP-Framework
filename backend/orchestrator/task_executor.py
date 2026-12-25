from concurrent.futures import ThreadPoolExecutor

from agents import registry as agent_registry
from mcp_layer.client import mcp_client
from memory.store import agent_memory

# planner tool name -> (MCP tool name, argument builder)
TOOLS = {
    "calculator": ("calculator", lambda text, sid: {"expression": text}),
    "time": ("current_time", lambda text, sid: {}),
    "search": ("search", lambda text, sid: {"query": text}),
    "memory_store": ("memory_store", lambda text, sid: {"session_id": sid, "content": text}),
    "memory_search": ("memory_search", lambda text, sid: {"session_id": sid, "query": text}),
}


class TaskExecutor:

    def __init__(self, agents=agent_registry, client=mcp_client):
        self.agents = agents
        self.client = client

    def run_step(self, step, done, session_id, emit, cancelled, history=""):

        result = {**step, "status": "success", "output": ""}

        if cancelled and cancelled.is_set():
            result.update(status="skipped", output="Cancelled by client.")
            return result

        emit("step_start", {"id": step["id"], "agent": step["agent"], "tool": step["tool"]})

        try:
            failed = [d for d in step["depends_on"] if done[d]["status"] != "success"]
            if failed:
                result["status"] = "skipped"
                result["output"] = f"Skipped: step(s) {failed} did not succeed."
            else:
                result["output"] = self._perform(step, done, session_id, history)
        except Exception as exc:
            result["status"] = "failed"
            result["output"] = f"{type(exc).__name__}: {str(exc)[:200]}"

        agent_memory.add(result, session_id)
        emit("step_end", result)
        return result

    def _perform(self, step, done, session_id, history):

        context = "\n\n".join(
            f"[Step {d}, {done[d]['agent']}]\n{done[d]['output']}" for d in step["depends_on"]
        )
        task = step["task"]
        if context:
            task += f"\n\nResults from earlier steps (use them):\n{context}"

        tool = step["tool"]
        if tool != "none":
            name, build = TOOLS[tool]
            output = self.client.call(name, build(step["input"] or step["task"], session_id))
            if tool not in ("search", "memory_search"):
                return output
            label = "Search results" if tool == "search" else "Stored memory"
            task += f"\n\n{label}:\n{output}"

        # dependent steps already receive the relevant context from earlier outputs
        if history and not step["depends_on"]:
            task += f"\n\nConversation so far:\n{history}"

        return self.agents.get(step["agent"]).execute(task)

    def execute(self, plan, session_id="default", emit=lambda event, data: None, cancelled=None, history=""):

        done = {}
        pending = list(plan)

        with ThreadPoolExecutor(max_workers=4) as pool:
            while pending:
                ready = [s for s in pending if all(d in done for d in s["depends_on"])]
                if not ready:
                    raise ValueError("Unresolvable dependencies in plan")
                for result in pool.map(lambda s: self.run_step(s, done, session_id, emit, cancelled, history), ready):
                    done[result["id"]] = result
                pending = [s for s in pending if s["id"] not in done]

        return [done[s["id"]] for s in plan]
