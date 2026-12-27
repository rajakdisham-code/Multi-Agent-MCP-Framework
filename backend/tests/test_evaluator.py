"""Tests for the restricted evaluator. Expected values are written by hand."""
import json
import sys
import unittest
from pathlib import Path

BENCH = Path(__file__).parent.parent / "benchmarks"
sys.path.insert(0, str(BENCH))
import dev_evaluator as E  # noqa: E402
import dev_grader as G  # noqa: E402


def values(code, *calls):
    return [r["v"] for r in E.run({"code": code, "fn": "f", "calls": [list(c) for c in calls] or [[]]})]


class EvaluatorTests(unittest.TestCase):

    def test_reference_and_broken_solutions_for_all_tasks(self):
        for task in json.loads((BENCH / "dev_tasks.json").read_text(encoding="utf-8")):
            fence = lambda code: f"```python\n{code}\n```\n{G.answer_line(task)}"
            self.assertTrue(G.grade(task, [fence(G.reference(task))], E.run)["passed"], task["id"])
            self.assertFalse(G.grade(task, [fence(G.broken(task))], E.run)["passed"], task["id"])

    def test_semantics(self):
        self.assertEqual(values("def f(x):\n    return max(0, min(50, 8 + 2 * x))", (-10,), (3,), (30,)), [0, 14, 50])
        self.assertEqual(values("def f():\n    return 'plan a'.title()"), ["Plan A"])
        self.assertEqual(values("import math\ndef f(x):\n    return math.ceil(x / 3) + math.floor(x / 3)", (10,)), [7])
        code = ("def f(x):\n    try:\n        y = 10 / x\n    except ZeroDivisionError as e:\n        return 'zero'\n"
                "    else:\n        return y")
        self.assertEqual(values(code, (0,), (4,)), ["zero", 2.5])
        self.assertEqual(values("def f(x):\n    if x:\n        y = 1\n    return y", (0,)), ["UnboundLocalError"])
        self.assertEqual(values("def f():\n    a = [3, 1, 2]\n    a.sort(key=lambda v: -v)\n    return a[0]"), [3])
        self.assertEqual(values("def f(x):\n    raise ValueError(f'bad {x}')", (1,)), ["ValueError"])

    def test_unsafe_or_unsupported_code_is_rejected(self):
        for code in (
            "import os\ndef f():\n    return 1",
            "from math import sqrt\ndef f():\n    return 1",
            "def f():\n    return open('x')",
            "def f():\n    return __import__('os')",
            "def f():\n    return ().__class__",
            "def f():\n    return '{0.__class__}'.format(1)",
            "def f():\n    return 'a' * 10**9",
            "def f():\n    return 9 ** 9 ** 9",
            "def f():\n    return f'{1:>100000000}'",
            "def f():\n    return [0 for a in range(9999) for b in range(9999)]",
            "def f():\n    return f()",
            "def f():\n    while True:\n        pass",
            "def f():\n    try:\n        return [0 for a in range(999) for b in range(999)]\n    except Exception:\n        return 1",
        ):
            with self.assertRaises(E.Unsupported, msg=code):
                values(code)


if __name__ == "__main__":
    unittest.main()
