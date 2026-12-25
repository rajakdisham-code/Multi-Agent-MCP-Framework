"""20 development tasks: original (git) vs current. Generation and grading are separate.

  python -m benchmarks.dev_benchmark validate   # Docker only: tests sandbox and checks, no Gemini
  python -m benchmarks.dev_benchmark run        # Gemini calls; no generated code is executed
  python -m benchmarks.dev_benchmark report     # grades in Docker and writes the report
"""
import argparse
import ast
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import types
import uuid
from pathlib import Path

HERE = Path(__file__).parent
BACKEND = HERE.parent
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE))
import dev_grader as G  # noqa: E402

TIMEOUT, RETRIES = 60, 2
AGENTS = ("Research Agent", "Coding Agent", "Math Agent", "Reviewer Agent")


def load_tasks():
    return json.loads((HERE / "dev_tasks.json").read_text(encoding="utf-8"))


class LLM:
    """The same model object for both systems; records prompts, usage and errors."""

    def __init__(self):
        from dotenv import load_dotenv
        from langchain_google_genai import ChatGoogleGenerativeAI
        load_dotenv(BACKEND / ".env")
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self.real = ChatGoogleGenerativeAI(model=self.model, google_api_key=os.getenv("GOOGLE_API_KEY"),
                                           timeout=TIMEOUT, max_retries=RETRIES)
        self.local, self.lock = threading.local(), threading.Lock()

    def start(self, task):
        self.task, self.calls, self.plan, self.errors = task, [], [], []

    def invoke(self, prompt, *args, **kwargs):
        agent = getattr(self.local, "agent", None)
        if getattr(self.local, "is_last", False) and self.task["answer"]:
            prompt += f"\n\nEnd with this as the very last line:\nANSWER: {self.task['answer_spec']}"
        try:
            reply = self.real.invoke(prompt)
        except Exception as exc:
            self.errors.append(f"{type(exc).__name__}: {str(exc)[:200]}")
            raise
        with self.lock:
            self.calls.append({"agent": agent or "Planner Agent", "prompt": prompt, "raw": reply.content,
                               "usage": reply.usage_metadata or {}})
        return reply


def child(system, directory, trial, out, stamp):
    sys.path.insert(0, directory)
    os.chdir(directory)
    llm = LLM()
    sys.modules["llm.gemini"] = types.SimpleNamespace(llm=llm)
    from agents import registry
    from orchestrator.orchestrator import Orchestrator

    def wrap(name):
        agent = registry.get(name)
        run = agent.execute

        def execute(task):
            if name == "Planner Agent":
                llm.plan = run(task)
                return llm.plan
            llm.local.agent = name
            llm.local.is_last = bool(llm.plan) and task.startswith(llm.plan[-1]["task"])
            try:
                return run(task)
            finally:
                llm.local.agent, llm.local.is_last = None, False

        agent.execute = execute

    for name in (*AGENTS, "Planner Agent"):
        wrap(name)
    orchestrator = Orchestrator()
    records = json.loads(Path(out).read_text(encoding="utf-8")) if Path(out).exists() else {}

    for task in load_tasks():
        key = f"{system}:{trial}:{task['id']}"
        if key in records:
            continue
        llm.start(task)
        args = (task["request"], str(uuid.uuid4())) if system == "current" else (task["request"],)
        run, crash, began = {"plan": [], "results": []}, None, time.perf_counter()
        try:
            run = orchestrator.execute(*args)
        except Exception as exc:
            crash = f"{type(exc).__name__}: {str(exc)[:200]}"
        latency = time.perf_counter() - began
        if llm.errors:  # API failure after retries: not a result, resume later
            raise SystemExit(f"Stopped at {key}: {llm.errors[0]}")
        records[key] = {"system": system, "trial": trial, "id": task["id"], "stamp": stamp,
                        "model": llm.model, "plan": run["plan"], "crash": crash,
                        "outputs": [str(r.get("output", "")) for r in run["results"]],
                        "statuses": [r.get("status") for r in run["results"]],
                        "calls": llm.calls, "latency": latency}
        Path(out).write_text(json.dumps(records, indent=1, default=str), encoding="utf-8")
        print(key, "crash" if crash else "done", f"{latency:.1f}s")
        time.sleep(7 * max(1, len(llm.calls)))  # free-tier pacing, outside the timed region


DEV_IDS = [f"T{n:03}" for start in (1, 21, 41, 61) for n in range(start, start + 5)]


def no_dynamic_execution(root):
    """Neither implementation may contain a way to execute text as Python."""
    for path in root.rglob("*.py"):
        parts = path.relative_to(root).parts
        if "benchmarks" in parts or "venv" in parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("exec", "eval", "compile", "__import__"):
                raise SystemExit(f"STOP: {node.func.id}() found in {'/'.join(parts)}")


def run_all(trials, ref):
    from handoff_benchmark import fingerprint, git, prepare
    commit = git("rev-parse", ref).decode().strip()
    stamp = fingerprint(commit)
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / "dev_runs.json"
    if out.exists() and any(r["stamp"] != stamp for r in json.loads(out.read_text(encoding="utf-8")).values()):
        raise SystemExit("Code or baseline changed since these runs. Rename results\\dev_runs.json first.")
    if [t["id"] for t in load_tasks()] != DEV_IDS:
        raise SystemExit("STOP: dev_tasks.json is not exactly the 20 development tasks.")
    dirty = git("status", "--porcelain", "--", "backend/*.py", "backend/benchmarks/dev_tasks.json").decode()
    if dirty.strip():
        raise SystemExit("STOP: commit these first so the commit hash describes the code:\n" + dirty)
    manifest = {
        "original_commit": commit, "current_commit": git("rev-parse", "HEAD").decode().strip(),
        "fingerprint": stamp, "tasks_sha256": hashlib.sha256((HERE / "dev_tasks.json").read_bytes()).hexdigest(),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), "trials": trials, "timeout_s": TIMEOUT,
        "api_retries": RETRIES, "temperature": "model default", "pacing_s_per_call": 7,
        "python": sys.version, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "completed": None}
    record = RESULTS / f"dev_manifest_{time.strftime('%Y%m%d_%H%M%S')}.json"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        dirs = prepare(commit, tmp)
        for directory in dirs.values():
            no_dynamic_execution(directory)
        record.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("Preflight passed. Original", commit[:7], "| current", manifest["current_commit"][:7])
        for trial in range(1, trials + 1):
            for system in (["original", "current"] if trial % 2 else ["current", "original"]):
                code = subprocess.run([sys.executable, "-W", "ignore", __file__, "--child", system,
                                       str(dirs[system]), str(trial), str(out), stamp]).returncode
                if code:
                    raise SystemExit(code)
    if fingerprint(commit) != stamp:
        raise SystemExit("STOP: code changed during the run; these results are not valid.")
    manifest.update(completed=time.strftime("%Y-%m-%d %H:%M:%S"), code_unchanged=True,
                    runs=len(json.loads(out.read_text(encoding="utf-8"))))
    record.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("RUN COMPLETE:", manifest["runs"], "runs. No code was executed or graded.")


def validate():
    probe = ("def f():\n    import socket, os\n    r = []\n"
             "    for a in (lambda: socket.create_connection(('1.1.1.1', 53), 2), lambda: open('/x', 'w')):\n"
             "        try:\n            a(); r.append('ALLOWED')\n        except OSError:\n            r.append('blocked')\n"
             "    r.append('key-visible' if os.getenv('GOOGLE_API_KEY') else 'no-key')\n    return r")
    got = G.docker_run({"code": probe, "fn": "f", "calls": [[]]})
    isolated = got is not None and [x["v"] for x in got[0]["v"]] == ["blocked", "blocked", "no-key"]
    print("PASS" if isolated else "FAIL", "sandbox blocks network and writes, and has no API key")
    loop = G.docker_run({"code": "def f():\n    while True: pass", "fn": "f", "calls": [[]]}, timeout=10)
    print("PASS" if loop is None else "FAIL", "endless loop is killed")
    ok = isolated and loop is None
    for task in load_tasks():
        fence = lambda code: f"```python\n{code}\n```\n{G.answer_line(task)}"
        good = G.grade(task, [fence(G.reference(task))])
        bad = G.grade(task, [fence(G.broken(task))])
        passed = good["passed"] and not bad["passed"]
        ok = ok and passed
        print("PASS" if passed else "FAIL", task["id"], "" if passed else (good["reason"], bad["reason"]))
    print("VALIDATION PASSED" if ok else "VALIDATION FAILED")


def report():
    tasks = {t["id"]: t for t in load_tasks()}
    records = json.loads((RESULTS / "dev_runs.json").read_text(encoding="utf-8"))
    for r in records.values():
        r.update(G.grade(tasks[r["id"]], r["outputs"]))
        last_prompts = [c["prompt"] for c in r["calls"] if c["agent"] != "Planner Agent"]
        upstream = r["outputs"][0][:80] if r["outputs"] else ""
        r["handoff_failed"] = not (len(r["plan"]) >= 2 and upstream and any(upstream in p for p in last_prompts))
        r["extra_invocations"] = max(0, len(r["plan"]) - 2)
        r["manual_intervention"] = bool(r["crash"]) or not r["outputs"]
    summary, lines = {}, ["task | original | current"]
    for system in ("original", "current"):
        rows = [r for r in records.values() if r["system"] == system]
        if not rows:
            continue
        times = sorted(r["latency"] for r in rows)
        tokens = [c["usage"] for r in rows for c in r["calls"]]
        summary[system] = {
            "runs": len(rows), "passed": sum(r["passed"] for r in rows),
            "completion_rate": round(sum(r["passed"] for r in rows) / len(rows), 3),
            "failed_handoffs": sum(r["handoff_failed"] for r in rows),
            "extra_invocations": sum(r["extra_invocations"] for r in rows),
            "manual_interventions": sum(r["manual_intervention"] for r in rows),
            "llm_calls": len(tokens),
            "input_tokens": sum(u.get("input_tokens", 0) for u in tokens),
            "output_tokens": sum(u.get("output_tokens", 0) for u in tokens),
            "latency_median_s": round(statistics.median(times), 1),
            "latency_p90_s": round(times[int(0.9 * (len(times) - 1))], 1)}
    for tid in tasks:
        cells = []
        for system in ("original", "current"):
            rows = [r for r in records.values() if r["system"] == system and r["id"] == tid]
            cells.append(f"{sum(r['passed'] for r in rows)}/{len(rows)}")
        lines.append(f"{tid} | {cells[0]} | {cells[1]}")
    full = len(summary) == 2 and summary["original"]["runs"] == summary["current"]["runs"] and \
        summary["current"]["runs"] % len(tasks) == 0
    failures = [{"run": k, "reason": r["reason"] or r["crash"]} for k, r in records.items() if not r["passed"]]
    (RESULTS / "dev_report.json").write_text(json.dumps(
        {"complete": full, "summary": summary, "per_task": lines, "failures": failures}, indent=2), encoding="utf-8")
    print("\n".join(lines))
    print(json.dumps(summary, indent=2))
    if not full:
        print("INCOMPLETE: some runs are missing.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        _, _, system, directory, trial, out, stamp = sys.argv
        child(system, directory, int(trial), out, stamp)
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("mode", choices=["validate", "run", "report"])
        parser.add_argument("--trials", type=int, default=3)
        parser.add_argument("--baseline-ref", default="2af0c4c")
        a = parser.parse_args()
        {"validate": validate, "run": lambda: run_all(a.trials, a.baseline_ref), "report": report}[a.mode]()
