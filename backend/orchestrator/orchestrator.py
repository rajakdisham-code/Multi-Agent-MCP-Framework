from agents import registry

from memory.conversation import ConversationMemory
from orchestrator.task_executor import TaskExecutor


class Orchestrator:

    def __init__(self, memory=None):

        self.planner = registry.get("Planner Agent")

        self.executor = TaskExecutor()

        self.memory = memory or ConversationMemory()

    def execute(self, task: str, session_id: str = "default", emit=lambda event, data: None, cancelled=None):

        emit("planning", {})

        history = self.memory.context(session_id)
        request = f"Conversation so far:\n{history}\n\nCurrent request: {task}" if history else task

        plan = self.planner.execute(request)

        emit("plan", {"plan": plan})

        results = self.executor.execute(plan, session_id, emit, cancelled, history)

        answer = "\n\n".join(r["output"] for r in results if r["status"] == "success")
        if answer:
            try:
                self.memory.add_turn(session_id, task, answer)
            except Exception as exc:  # a failed summary must not fail the request
                print("Memory update failed:", type(exc).__name__)

        return {
            "plan": plan,
            "results": results,
        }
