"""Session memory tests with a fake summariser (no API calls)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.conversation import ConversationMemory


class MemoryTests(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "m.db"

    def memory(self, mode="window", summarize=lambda s, u, a: f"{s} {u}".strip()):
        return ConversationMemory(self.db, mode=mode, window=2, summarize=summarize)

    def fill(self, memory, session="a"):
        for i in range(4):
            memory.add_turn(session, f"question{i}", f"answer{i}")

    def test_window_summarises_old_turns(self):
        memory = self.memory()
        self.fill(memory)
        context = memory.context("a")
        self.assertIn("question0 question1", context)
        self.assertNotIn("answer0", context)
        self.assertIn("answer3", context)

    def test_full_mode_keeps_everything(self):
        memory = self.memory("full")
        self.fill(memory)
        self.assertIn("answer0", memory.context("a"))

    def test_sessions_are_isolated_and_persist(self):
        self.fill(self.memory())
        reopened = self.memory()
        self.assertIn("answer3", reopened.context("a"))
        self.assertEqual(reopened.context("b"), "")
        reopened.clear("a")
        self.assertEqual(reopened.context("a"), "")

    def test_failed_summary_loses_nothing(self):
        def broken(*args):
            raise RuntimeError

        memory = self.memory(summarize=broken)
        with self.assertRaises(RuntimeError):
            self.fill(memory)
        self.assertIn("answer0", memory.context("a"))


if __name__ == "__main__":
    unittest.main()
