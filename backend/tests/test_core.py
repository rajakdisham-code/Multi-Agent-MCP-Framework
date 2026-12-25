"""Offline tests: real MCP server and client, fake LLM agents."""
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.modules["llm.gemini"] = types.SimpleNamespace(llm=None)  # no API key needed

from agents.planner_agent import parse_plan
from mcp_layer.client import MCPClient, MCPError
from orchestrator.task_executor import TaskExecutor


class Echo:
    def __init__(self):
        self.seen = []

    def execute(self, task):
        self.seen.append(task)
        return "RESEARCH-NOTES" if task.startswith("Research") else "done"


def step(i, agent="Research Agent", tool="none", task="x", input="", depends_on=()):
    return dict(id=i, agent=agent, tool=tool, task=task, input=input, depends_on=list(depends_on))


class CoreTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.client = MCPClient(db_path=Path(cls.tmp.name) / "test.db")
        assert cls.client.connect(), cls.client.error

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.tmp.cleanup()

    def test_discovery(self):
        self.assertEqual(
            set(self.client.tools),
            {"calculator", "current_time", "search", "memory_store", "memory_search"},
        )

    def test_calculator(self):
        cases = {"12.5 * 4": 50.0, "6 * 7": 42, "(2 + 3) * -4": -20, "10 / 4": 2.5}
        for expression, expected in cases.items():
            self.assertEqual(float(self.client.call("calculator", {"expression": expression})), expected)

    def test_calculator_errors(self):
        for bad in ("1/0", "__import__('os')", "9**999", "2 +"):
            with self.assertRaises(MCPError):
                self.client.call("calculator", {"expression": bad})

    def test_memory_isolation(self):
        self.client.call("memory_store", {"session_id": "a", "content": "favourite language is Rust"})
        self.assertIn("Rust", self.client.call("memory_search", {"session_id": "a", "query": "language"}))
        self.assertNotIn("Rust", self.client.call("memory_search", {"session_id": "b", "query": "language"}))

    def test_dependency_output_is_passed(self):
        agent = Echo()
        executor = TaskExecutor(agents={"Research Agent": agent, "Coding Agent": agent}, client=self.client)
        executor.execute([
            step(1, task="Research sorting"),
            step(2, "Coding Agent", task="Write code", depends_on=[1]),
        ])
        self.assertIn("RESEARCH-NOTES", agent.seen[1])

    def test_failure_is_isolated(self):
        executor = TaskExecutor(agents={"Research Agent": Echo()}, client=self.client)
        results = executor.execute([
            step(1, tool="calculator", input="1/0"),
            step(2, depends_on=[1]),
            step(3),
        ])
        self.assertEqual([r["status"] for r in results], ["failed", "skipped", "success"])

    def test_unavailable_server(self):
        client = MCPClient(server_path="missing.py", timeout=5)
        with self.assertRaises(MCPError):
            client.call("current_time", {})

    def test_plan_validation(self):
        for bad in ("not json", "[]", '[{"id":1,"agent":"Nobody","task":"x"}]',
                    '[{"id":1,"agent":"Math Agent","task":"x","depends_on":[2]}]'):
            with self.assertRaises(ValueError):
                parse_plan(bad)


if __name__ == "__main__":
    unittest.main()
