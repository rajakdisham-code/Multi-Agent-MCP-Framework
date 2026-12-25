"""Inter-agent handoff: original implementation (from git) vs current working tree.

  python -m benchmarks.handoff_benchmark validate   # fake LLM, no Gemini calls
  python -m benchmarks.handoff_benchmark smoke      # 3 tasks on Gemini
  python -m benchmarks.handoff_benchmark full       # 30 tasks on Gemini (needs a passed validate)

Each system runs from its own temporary copy, in its own process, through its real
Orchestrator. Only llm.gemini is replaced, to record prompts and add the private data.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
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
import handoff_tasks as T  # noqa: E402

SPEC = "\n\nFinish with this as the very last line, on its own:\nANSWER: {}"


class Harness:
    """Stands in for llm.gemini.llm in both systems."""

    def __init__(self, mode, delay):
        self.mode, self.delay = mode, delay
        self.local, self.lock = threading.local(), threading.Lock()
        if mode in ("smoke", "full"):
            from dotenv import load_dotenv
            from langchain_google_genai import ChatGoogleGenerativeAI
            load_dotenv(BACKEND / ".env")
            self.model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
            self.real = ChatGoogleGenerativeAI(model=self.model, google_api_key=os.getenv("GOOGLE_API_KEY"))
        else:
            self.model = f"fake-{mode}"

    def start(self, task):
        self.task, self.calls, self.first_output, self.injected, self.errors = task, [], "", False, []

    def invoke(self, prompt, *args, **kwargs):
        agent = getattr(self.local, "agent", None)  # None means the planner
        with self.lock:
            role = "planner" if agent is None else "downstream"
            if agent == "Research Agent" and not self.injected:
                role, self.injected = "first", True
        if role == "first":
            prompt += f"\n\nYour private data (only you have it):\n{self.task['private']}"
        elif role == "downstream":
            prompt += SPEC.format(self.task["spec"])
        try:
            content, usage = self._answer(role, prompt)
        except Exception as exc:
            self.errors.append(f"{type(exc).__name__}: {str(exc)[:200]}")
            raise
        text = content if isinstance(content, str) else "".join(
            b if isinstance(b, str) else b.get("text", "") for b in content)
        if role == "first":
            self.first_output = text
        self.calls.append({"agent": agent or "Planner Agent", "role": role, "prompt": prompt,
                           "output": text, "usage": usage})
        return types.SimpleNamespace(content=content, usage_metadata=usage)

    def _answer(self, role, prompt):
        if self.mode in ("smoke", "full"):
            time.sleep(self.delay)
            reply = self.real.invoke(prompt)
            return reply.content, reply.usage_metadata
        # fake LLM: it can only use what is in its own prompt
        task = self.task
        if role == "planner":
            steps = [{"id": 1, "agent": "Research Agent", "tool": "none", "task": "report", "input": "",
                      "depends_on": []},
                     {"id": 2, "agent": "Coding Agent", "tool": "none", "task": "use it", "input": "",
                      "depends_on": [1]}]
            return json.dumps(steps), None
        if role == "first":
            name = f"NAME: Zorvex-{task['suffix']}\n" if task["group"] == "C" else ""
            return name + prompt, None
        first = prompt  # an oracle answers from the delivered text only
        if not T.delivered(task, first, prompt):
            return "ANSWER: unknown", None
        want = T.expected(task, first)
        if self.mode == "wrong":  # received the data but misuses it; right value appears incidentally
            return f"x = {want}\nANSWER: 1", None
        return f"ANSWER: {want}", None


def child(system, directory, mode, delay, ids, out):
    sys.path.insert(0, directory)
    os.chdir(directory)
    harness = Harness(mode, delay)
    sys.modules["llm.gemini"] = types.SimpleNamespace(llm=harness)

    from agents import registry
    from orchestrator.orchestrator import Orchestrator

    def tag(name):
        agent = registry.get(name)
        run = agent.execute

        def execute(task):
            harness.local.agent = name
            try:
                return run(task)
            finally:
                harness.local.agent = None

        agent.execute = execute

    for name in ("Research Agent", "Coding Agent", "Math Agent", "Reviewer Agent"):
        tag(name)
    orchestrator = Orchestrator()
    records = json.loads(Path(out).read_text(encoding="utf-8")) if Path(out).exists() else {}

    for task in T.build():
        key = f"{system}:{task['id']}"
        if task["id"] not in ids or key in records:
            continue
        harness.start(task)
        args = (task["request"], str(uuid.uuid4())) if system == "current" else (task["request"],)
        run, crash = {"plan": [], "results": []}, None
        try:
            run = orchestrator.execute(*args)
        except Exception as exc:
            crash = f"{type(exc).__name__}: {str(exc)[:200]}"
        if harness.errors:  # an API failure is not a result: stop, and resume later
            raise SystemExit(f"Stopped at {key}: {harness.errors[0]}")
        records[key] = evaluate(system, task, harness, run, crash)
        Path(out).write_text(json.dumps(records, indent=1), encoding="utf-8")
        r = records[key]
        print(key, "delivered" if r["delivered"] else "NOT delivered", "| pass" if r["passed"] else "| fail")


def evaluate(system, task, harness, run, crash):
    first = harness.first_output
    two_step = len(run["plan"]) >= 2
    downstream = [c for c in harness.calls if c["role"] == "downstream"]
    got = two_step and harness.injected and any(T.delivered(task, first, c["prompt"]) for c in downstream)
    final = str(run["results"][-1].get("output", "")) if run["results"] else ""
    leaks = [{"secret": s, "role": c["role"]} for c in harness.calls for s in task["secrets"]
             if c["role"] != "first" and T.has(s, T.plain(c["prompt"]))
             and not (c["role"] == "downstream" and T.has(s, T.plain(first)))]
    return {"system": system, "task": task, "plan": run["plan"], "results": run["results"],
            "calls": harness.calls, "crash": crash, "injected": harness.injected, "delivered": bool(got),
            "passed": two_step and T.correct(task, first, final),
            "expected": T.expected(task, first), "leaks": leaks,
            "first_agent_already_solved": task["group"] == "A" and T.has(task["answer"], T.plain(first))}


def git(*args):
    return subprocess.run(["git", *args], cwd=BACKEND.parent, capture_output=True, check=True).stdout


def prepare(ref, tmp):
    """Original = `git archive` of the commit. Current = copy of the working tree."""
    original = Path(tmp) / "original"
    with tarfile.open(fileobj=io.BytesIO(git("archive", ref, "backend"))) as tar:
        tar.extractall(original)
    executor = (original / "backend" / "orchestrator" / "task_executor.py").read_text(encoding="utf-8")
    if "depends_on" in executor:
        raise SystemExit(f"{ref} already has the new executor. Pass --baseline-ref <original commit>.")
    current = Path(tmp) / "current"
    shutil.copytree(BACKEND, current, ignore=shutil.ignore_patterns(".env", "*.db", "results", "__pycache__"))
    return {"original": original / "backend", "current": current}


def summarise(records):
    summary = {}
    for system in ("original", "current"):
        rows = [r for r in records.values() if r["system"] == system]
        summary[system] = {}
        for group in ("A", "B", "C", "all"):
            g = [r for r in rows if group in ("all", r["task"]["group"])]
            if not g:
                continue
            got = [r for r in g if r["delivered"]]
            unsolved = [r for r in got if not r["first_agent_already_solved"]]
            summary[system][group] = {
                "completion": f"{sum(r['passed'] for r in g)}/{len(g)}",
                "delivery": f"{len(got)}/{len(g)}",
                "utilization": f"{sum(r['passed'] for r in got)}/{len(got)}",
                "utilization_excl_presolved": f"{sum(r['passed'] for r in unsolved)}/{len(unsolved)}",
                "not_injected": sum(not r["injected"] for r in g),
                "leaks": sum(len(r["leaks"]) for r in g)}
    return summary


def fingerprint(commit):
    """A validation pass only counts for this exact code and baseline."""
    files = sorted(p for p in BACKEND.rglob("*.py") if "venv" not in p.parts)
    return hashlib.sha256(commit.encode() + b"".join(p.read_bytes() for p in files)).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["validate", "smoke", "full"])
    parser.add_argument("--baseline-ref", default="HEAD")
    parser.add_argument("--delay", type=float, default=7)
    args = parser.parse_args()

    commit = git("rev-parse", args.baseline_ref).decode().strip()
    RESULTS.mkdir(exist_ok=True)
    gate = RESULTS / "handoff_validated.txt"
    if args.mode == "full" and (not gate.exists() or gate.read_text() != fingerprint(commit)):
        raise SystemExit("Run `validate` first (and again after any code change).")

    ids = [1, 11, 21] if args.mode == "smoke" else list(range(1, 31))
    ok = True
    for mode in (["oracle", "wrong"] if args.mode == "validate" else [args.mode]):
        out = RESULTS / f"handoff_{mode}.json"
        if args.mode == "validate":
            out.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            for system, directory in prepare(commit, tmp).items():
                code = subprocess.run([sys.executable, "-W", "ignore", __file__, "--child", system, str(directory),
                                       mode, str(args.delay), ",".join(map(str, ids)), str(out)]).returncode
                if code:
                    raise SystemExit(code)
        records = json.loads(out.read_text(encoding="utf-8"))
        summary = {"baseline_commit": commit, "mode": mode, **summarise(records)}
        (RESULTS / f"handoff_{mode}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2))

        if args.mode == "validate":
            o, c = summary["original"]["all"], summary["current"]["all"]
            checks = {
                "current delivers all 30": c["delivery"] == "30/30",
                "current completion is correct for this fake": c["completion"] == ("30/30" if mode == "oracle" else "0/30"),
                "original delivers none": o["delivery"] == "0/30",
                "original completes none": o["completion"] == "0/30",
                "no leaks": o["leaks"] == 0 and c["leaks"] == 0,
                "data injected in every task": o["not_injected"] == 0 and c["not_injected"] == 0,
            }
            for name, passed in checks.items():
                print("PASS" if passed else "FAIL", f"[{mode}]", name)
            ok = ok and all(checks.values())

    if args.mode == "validate":
        if ok:
            gate.write_text(fingerprint(commit))
        print("VALIDATION PASSED" if ok else "VALIDATION FAILED")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        _, _, system, directory, mode, delay, ids, out = sys.argv
        child(system, directory, mode, float(delay), [int(i) for i in ids.split(",")], out)
    else:
        main()
