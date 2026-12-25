"""Token use on identical multi-turn conversations: full-history replay vs window + summary.

Totals are provider-reported and include planner, agent and summarisation calls.
About 75 LLM calls. Re-running resumes; a conversation with any error is not recorded.
"""
import argparse
import re
import uuid

from benchmarks.common import RESULTS, load, save, track
from memory.conversation import ConversationMemory
from orchestrator.orchestrator import Orchestrator

# (user message, word-start patterns the answer must match to count as correct)
CONVERSATIONS = [
    [
        ("My project is called Nimbus and it uses PostgreSQL. Acknowledge briefly.", ["nimbus"]),
        ("Explain what database indexing is.", ["index"]),
        ("Explain the difference between B-tree and hash indexes.", ["hash"]),
        ("What is connection pooling?", ["pool"]),
        ("Explain database transactions.", ["transaction"]),
        ("What is my project called?", ["nimbus"]),
        ("Which database does my project use?", ["postgres"]),
        ("Write a SQL query to create an index on a users email column.", ["create", "index"]),
    ],
    [
        ("I prefer Go and my service must handle 500 requests per second. Acknowledge briefly.", [r"go\b"]),
        ("Explain what a load balancer does.", ["balanc"]),
        ("Explain the token bucket algorithm.", ["token"]),
        ("What is horizontal scaling?", ["horizontal"]),
        ("Explain caching strategies.", ["cach"]),
        ("What request rate must my service handle?", ["500"]),
        ("Which language do I prefer?", [r"go\b"]),
        ("Write a small health check handler in my preferred language.", ["func"]),
    ],
]


def run(mode, turns, tracker, rows, db, checkpoint):
    """Runs the turns not yet recorded. A failed turn is rolled back so it can be retried."""
    orchestrator = Orchestrator(ConversationMemory(db, mode=mode))
    session = f"bench-{uuid.uuid4()}" if not rows else rows[0]["session"]
    for message, expected in turns[len(rows):]:
        tracker.reset()
        snapshot = db.read_bytes()
        try:
            results = orchestrator.execute(message, session)["results"]
            if tracker.errors or any(r["status"] != "success" for r in results):
                raise RuntimeError(tracker.errors or "a step failed")
        except Exception as exc:
            db.write_bytes(snapshot)
            raise SystemExit(f"Stopped ({type(exc).__name__}: {str(exc)[:80]}). Re-run to resume.")
        answer = "\n".join(r["output"] for r in results)
        rows.append({"session": session, "message": message,
                     "correct": all(re.search(r"\b" + w, answer.lower()) for w in expected),
                     "answer": answer, **tracker.usage})
        checkpoint()
        print(mode, len(rows), rows[-1]["total"], "tokens", "OK" if rows[-1]["correct"] else "WRONG")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=7, help="seconds before each LLM call")
    parser.add_argument("--turns", type=int, default=8, help="turns per conversation (lower for a trial run)")
    args = parser.parse_args()

    tracker = track(args.delay)
    stem = f"tokens_{tracker.model}_{args.turns}turns"
    data = load(f"{stem}.json")
    RESULTS.mkdir(exist_ok=True)
    for i, conversation in enumerate(CONVERSATIONS):
        for mode in ("full", "window"):
            rows = data.setdefault(f"{mode}:{i}", [])
            db = RESULTS / f"{stem}_{mode}_{i}.db"
            if not rows:
                db.unlink(missing_ok=True)
            run(mode, conversation[:args.turns], tracker, rows, db, lambda: save(f"{stem}.json", data))

    summary = {}
    for mode in ("full", "window"):
        rows = [r for k, v in data.items() if k.startswith(mode + ":") for r in v]
        summary[mode] = {k: sum(r[k] for r in rows) for k in ("calls", "input", "output", "reasoning", "total")}
        summary[mode]["avg_total_per_turn"] = round(summary[mode]["total"] / len(rows))
        summary[mode]["correct"] = f"{sum(r['correct'] for r in rows)}/{len(rows)}"
    summary["reduction_percent"] = {
        k: round((1 - summary["window"][k] / summary["full"][k]) * 100, 1) for k in ("input", "total")
    }
    save(f"{stem}_summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()

