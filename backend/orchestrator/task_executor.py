from concurrent.futures import ThreadPoolExecutor
import re

from agents import registry as agent_registry
from tools.executor import ToolExecutor
from memory.store import agent_memory


class TaskExecutor:

    def __init__(self):
        self.tool_executor = ToolExecutor()

    def run_step(self, step):

        agent = agent_registry.get(step["agent"])
        tool = step["tool"]
        task = step["task"]

        # -----------------------------
        # Execute Tool
        # -----------------------------
        if tool == "none":

            output = agent.execute(task)

        elif tool == "time":

            output = self.tool_executor.execute("time")

        elif tool == "calculator":

            numbers = re.findall(r"\d+", task)

            if len(numbers) >= 2:

                a = float(numbers[0])
                b = float(numbers[1])

                task_lower = task.lower()

                if "+" in task or "add" in task_lower:
                    operation = "add"

                elif "-" in task or "subtract" in task_lower:
                    operation = "subtract"

                elif "*" in task or "multiply" in task_lower:
                    operation = "multiply"

                elif "/" in task or "divide" in task_lower:
                    operation = "divide"

                else:
                    operation = "add"

                output = self.tool_executor.execute(
                    "calculator",
                    a=a,
                    b=b,
                    operation=operation
                )

            else:

                output = "Unable to parse numbers."

        else:

            output = f"Unknown tool: {tool}"

        # -----------------------------
        # Result
        # -----------------------------
        result = {
            "agent": agent.name,
            "tool": tool,
            "task": task,
            "output": output
        }

        # Save to Memory
        agent_memory.add(result)

        return result

    def execute(self, plan):

        with ThreadPoolExecutor(max_workers=4) as executor:

            results = list(
                executor.map(
                    self.run_step,
                    plan
                )
            )

        return results