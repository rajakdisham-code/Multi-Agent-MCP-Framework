from agents import registry

from orchestrator.task_executor import TaskExecutor


class Orchestrator:

    def __init__(self):

        self.planner = registry.get("Planner Agent")

        self.executor = TaskExecutor()

    def execute(self, task: str):

        plan = self.planner.execute(task)

        results = self.executor.execute(plan)

        return {
            "plan": plan,
            "results": results,
        }