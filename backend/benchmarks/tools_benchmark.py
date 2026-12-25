"""12+ distinct tool calls through the executor and the real MCP server. No LLM calls.

The one LLM step (answering from search results) is replaced by an agent that returns
its prompt, so the check proves the search output reached the agent.
"""
import uuid

from benchmarks.common import save
from mcp_layer.client import mcp_client
from orchestrator.task_executor import TaskExecutor


class PromptEcho:
    def execute(self, task):
        return task


SID = f"bench-{uuid.uuid4()}"

# (tool, input, text that must appear in the output)
CASES = [
    ("calculator", "12.5 * 4", "50.0"),
    ("calculator", "(17 + 3) * 6", "120"),
    ("calculator", "2 ** 10", "1024"),
    ("calculator", "145 // 12", "12"),
    ("time", "", ":"),
    ("memory_store", "Project deadline is 14 March", "Stored"),
    ("memory_store", "The preferred database is PostgreSQL", "Stored"),
    ("memory_search", "project deadline", "14 March"),
    ("memory_search", "preferred database", "PostgreSQL"),
    ("search", "Binary search algorithm", "Search results:"),
    ("search", "Model Context Protocol", "Protocol"),
    ("search", "FastAPI framework", "FastAPI"),
]


def main():
    if not mcp_client.connect():
        raise SystemExit(f"MCP server unavailable: {mcp_client.error}")
    executor = TaskExecutor(agents={"Research Agent": PromptEcho()}, client=mcp_client)
    rows = []
    for i, (tool, text, expected) in enumerate(CASES, 1):
        step = {"id": 1, "agent": "Research Agent", "tool": tool, "task": "Use the tool",
                "input": text, "depends_on": []}
        result = executor.execute([step], SID)[0]
        passed = result["status"] == "success" and expected in result["output"]
        rows.append({"n": i, "tool": tool, "input": text, "passed": passed,
                     "output": result["output"][:200]})
        print("PASS" if passed else "FAIL", tool, text)
    passed = sum(r["passed"] for r in rows)
    save("tools.json", {"discovered": mcp_client.tools, "passed": passed, "total": len(rows), "calls": rows})
    print(f"\n{passed}/{len(rows)} successful invocations, tools discovered: {mcp_client.tools}")
    mcp_client.close()


if __name__ == "__main__":
    main()
