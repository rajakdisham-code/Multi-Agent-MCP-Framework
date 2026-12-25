"""Planner routing: original planner (read from git) vs current planner, same 20 tasks.

Headline metric: exact agent sequence. The original planner has no dependency field,
so dependency accuracy is reported separately and is not part of the headline.
About 40 LLM calls. Re-running resumes where it stopped.
"""
import argparse
import subprocess
from pathlib import Path

from agents.planner_agent import PlannerAgent
from benchmarks.common import load, save, track

R, C, M, V = "Research Agent", "Coding Agent", "Math Agent", "Reviewer Agent"

# (task, expected agent sequence, is a later step dependent on an earlier one)
TASKS = [
    ("Explain how a hash table handles collisions", [R], False),
    ("What is the CAP theorem?", [R], False),
    ("Compare REST and GraphQL", [R], False),
    ("Explain what a Python generator is", [R], False),
    ("Write a Python function that reverses a linked list", [C], False),
    ("Write a SQL query that finds the second highest salary", [C], False),
    ("Fix this code: def add(a, b) return a + b", [C], False),
    ("Create a JavaScript debounce function", [C], False),
    ("Research how quicksort works, then implement it in Python", [R, C], True),
    ("Find out what a bloom filter is and write one in Python", [R, C], True),
    ("Explain the token bucket algorithm and then code it", [R, C], True),
    ("Study Dijkstra's algorithm and implement it", [R, C], True),
    ("Write a merge sort, then review it for bugs", [C, V], True),
    ("Implement an LRU cache and have it reviewed", [C, V], True),
    ("Solve x^2 - 5x + 6 = 0", [M], False),
    ("What is the derivative of x^3 * ln(x)?", [M], False),
    ("Review this function for errors: def mean(x): return sum(x) / len(x)", [V], False),
    ("Check this claim for mistakes: binary search works on unsorted lists", [V], False),
    ("Research SHA-256, write a Python example using it, then review the code", [R, C, V], True),
    ("Research what rate limiting is, implement a limiter, and review it", [R, C, V], True),
]

# Written after the planner prompt was tuned on the 20 tasks above, and reported separately
HOLDOUT = [
    ("Explain how DNS resolution works", [R], False),
    ("Write a Python decorator that retries a failing function", [C], False),
    ("Write a regex that validates an IPv4 address", [C], False),
    ("Calculate the determinant of [[2, 3], [1, 4]]", [M], False),
    ("Integrate 2x + 5 with respect to x", [M], False),
    ("Look over this query for problems: SELECT * FROM users WHERE name = NULL", [V], False),
    ("Learn how consistent hashing works, then implement it in Python", [R, C], True),
    ("Investigate what a circuit breaker pattern is and code a small one", [R, C], True),
    ("Code a binary tree traversal and then check it for errors", [C, V], True),
    ("Research JWT authentication, implement token creation, and review the result", [R, C, V], True),
]
TUNED = len(TASKS)
TASKS += HOLDOUT


def original_planner(ref):
    root = Path(__file__).parent.parent
    source = subprocess.run(["git", "show", f"{ref}:backend/agents/planner_agent.py"], cwd=root,
                            capture_output=True, text=True, encoding="utf-8", check=True).stdout
    if "depends_on" in source:
        raise SystemExit(f"{ref} already contains the new planner. Pass --baseline-ref <old commit>.")
    namespace = {}
    exec(compile(source, "original_planner", "exec"), namespace)
    return namespace["PlannerAgent"]()


def score(planner, task, agents, dependent, tracker):
    tracker.reset()
    try:
        plan = planner.execute(task)
        got = [s["agent"] for s in plan]
    except Exception as exc:
        if tracker.errors:
            raise
        plan, got = [], [f"invalid plan: {type(exc).__name__}"]
    deps_ok = bool(plan) and len(plan) > 1 and all(s.get("depends_on") for s in plan[1:])
    return {"agents": got, "correct": got == agents,
            "dependency_ok": deps_ok if dependent else None, "tokens": tracker.usage["total"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-ref", default="HEAD")
    parser.add_argument("--delay", type=float, default=7, help="seconds before each LLM call")
    parser.add_argument("--limit", type=int, default=len(TASKS))
    args = parser.parse_args()

    planners = {"baseline": original_planner(args.baseline_ref), "current": PlannerAgent()}
    tracker = track(args.delay)
    out = f"routing_{tracker.model}.json"
    data = load(out)

    for i, (task, agents, dependent) in enumerate(TASKS[:args.limit]):
        for name, planner in planners.items():
            key = f"{name}:{i}"
            if key in data:
                continue
            data[key] = {"task": task, "expected": agents, **score(planner, task, agents, dependent, tracker)}
            save(out, data)
            print(key, "OK" if data[key]["correct"] else f"WRONG {data[key]['agents']}")

    summary = {}
    for name in planners:
        rows = [v for k, v in data.items() if k.startswith(name + ":")]
        deps = [r["dependency_ok"] for r in rows if r["dependency_ok"] is not None]
        summary[name] = {"tasks": len(rows), "routing_accuracy": sum(r["correct"] for r in rows) / len(rows),
                         "dependency_accuracy": sum(deps) / len(deps) if deps else None}
        held = [v["correct"] for k, v in data.items() if k.startswith(name + ":") and int(k.split(":")[1]) >= TUNED]
        summary[name]["holdout_accuracy"] = sum(held) / len(held) if held else None
    before, after = summary["baseline"]["routing_accuracy"], summary["current"]["routing_accuracy"]
    summary["change_points"] = round((after - before) * 100, 1)
    summary["relative_improvement_percent"] = round((after - before) / before * 100, 1) if before else None
    for name in planners:  # right agents AND, for multi-step tasks, the handoff declared
        rows = [v for k, v in data.items() if k.startswith(name + ":")]
        summary[name]["delegation_success"] = (
            sum(r["correct"] and r["dependency_ok"] is not False for r in rows) / len(rows))
    summary["delegation_success_change_points"] = round(
        (summary["current"]["delegation_success"] - summary["baseline"]["delegation_success"]) * 100, 1)
    save(f"routing_{tracker.model}_summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
