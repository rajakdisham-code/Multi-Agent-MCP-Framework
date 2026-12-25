"""SSE endpoint tests with fake planner and agents (no API calls)."""
import json
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.modules.setdefault("llm.gemini", types.SimpleNamespace(llm=None))

from fastapi.testclient import TestClient

import app as backend
from memory.conversation import ConversationMemory


class Fake:
    def __init__(self, plan=None):
        self.plan = plan

    def execute(self, task):
        if self.plan is None:
            raise RuntimeError("secret detail")
        return self.plan if task == "go" else "answer"


PLAN = [{"id": 1, "agent": "Research Agent", "tool": "none", "task": "x", "input": "", "depends_on": []}]


class SSETests(unittest.TestCase):

    def setUp(self):
        self.orchestrator = backend.orchestrator
        self.original = (self.orchestrator.planner, self.orchestrator.executor.agents, self.orchestrator.memory)
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.orchestrator.memory = ConversationMemory(Path(tmp.name) / "t.db")
        self.orchestrator.executor.agents = {"Research Agent": Fake(PLAN)}
        self.http = TestClient(backend.app)

    def tearDown(self):
        self.orchestrator.planner, self.orchestrator.executor.agents, self.orchestrator.memory = self.original

    def stream(self):
        text = self.http.post("/execute/stream", json={"message": "go"}).text
        lines = text.splitlines()
        events = [l.split(": ", 1)[1] for l in lines if l.startswith("event:")]
        data = [json.loads(l.split(": ", 1)[1]) for l in lines if l.startswith("data:")]
        return events, data

    def test_event_order(self):
        self.orchestrator.planner = Fake(PLAN)
        events, data = self.stream()
        self.assertEqual(events, ["planning", "plan", "step_start", "step_end", "done"])
        self.assertEqual(data[3]["output"], "answer")

    def test_error_event_hides_details(self):
        self.orchestrator.planner = Fake()
        events, data = self.stream()
        self.assertEqual(events, ["planning", "error"])
        self.assertNotIn("secret", data[1]["message"])

    def test_empty_message_rejected(self):
        self.assertEqual(self.http.post("/execute/stream", json={"message": ""}).status_code, 422)

    def test_cancelled_steps_are_skipped(self):
        cancelled = threading.Event()
        cancelled.set()
        results = self.orchestrator.executor.execute(PLAN, cancelled=cancelled)
        self.assertEqual(results[0]["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
