"""Full-history replay vs trimmed history, on conversations not used to design the method.

Trim keeps every user message and the latest answer, and cuts older answers to 200
characters. No extra LLM calls. About 65 calls; re-running resumes.
"""
import argparse

from benchmarks.common import RESULTS, load, save, track
from benchmarks.token_benchmark import run

# Turn 8 of the first and turn 7 of the second ask about an earlier ANSWER, which trimming may lose
CONVERSATIONS = [
    [
        ("I am building an app called Falcon with a Redis cache. Acknowledge briefly.", [r"falcon"]),
        ("Explain what a message queue is.", [r"queue"]),
        ("Compare RabbitMQ and Kafka.", [r"kafka"]),
        ("Explain what idempotency means in APIs.", [r"idempot"]),
        ("List four HTTP status codes a REST API should use and explain each.", [r"200"]),
        ("What is my app called?", [r"falcon"]),
        ("Which cache does my app use?", [r"redis"]),
        ("Which status codes did you list earlier?", [r"200", r"404"]),
    ],
    [
        ("My team has 6 developers and we deploy on Fridays. Acknowledge briefly.", [r"6|six"]),
        ("Explain what continuous integration is.", [r"integrat"]),
        ("Explain blue-green deployment.", [r"blue"]),
        ("What is a feature flag?", [r"flag"]),
        ("Describe three risks of deploying late in the week.", [r"risk|support|weekend"]),
        ("How many developers are on my team?", [r"6|six"]),
        ("What was the first deployment strategy you explained?", [r"blue"]),
        ("On which day do we deploy?", [r"friday"]),
    ],
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=7)
    args = parser.parse_args()

    tracker = track(args.delay)
    stem = f"trim_{tracker.model}"
    data = load(f"{stem}.json")
    RESULTS.mkdir(exist_ok=True)
    for i, conversation in enumerate(CONVERSATIONS):
        for mode in ("full", "trim"):
            rows = data.setdefault(f"{mode}:{i}", [])
            db = RESULTS / f"{stem}_{mode}_{i}.db"
            if not rows:
                db.unlink(missing_ok=True)
            run(mode, conversation, tracker, rows, db, lambda: save(f"{stem}.json", data))

    summary = {}
    for mode in ("full", "trim"):
        rows = [r for k, v in data.items() if k.startswith(mode + ":") for r in v]
        summary[mode] = {k: sum(r[k] for r in rows) for k in ("calls", "input", "output", "total")}
        summary[mode]["correct"] = f"{sum(r['correct'] for r in rows)}/{len(rows)}"
    summary["reduction_percent"] = {
        k: round((1 - summary["trim"][k] / summary["full"][k]) * 100, 1) for k in ("input", "total")
    }
    save(f"{stem}_summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
