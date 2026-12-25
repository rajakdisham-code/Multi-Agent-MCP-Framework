"""Grades outputs. Model-written code runs ONLY inside a locked-down Docker container."""
import ast
import json
import re
import subprocess
import uuid
from decimal import Decimal, InvalidOperation

IMAGE = "python:3.12-slim"

# Runs inside the container. Reads {code, fn, calls} from stdin, returns raw values.
RUNNER = r"""
import io, json, sys, contextlib
job = json.load(sys.stdin)
def enc(v):
    if isinstance(v, (list, tuple)):
        return {"t": type(v).__name__, "v": [enc(x) for x in v]}
    return {"t": type(v).__name__, "v": v if isinstance(v, (bool, int, float, str, type(None))) else repr(v)}
out = []
with contextlib.redirect_stdout(io.StringIO()):
    ns = {"__name__": "sandbox"}
    try:
        exec(job["code"], ns)
        for args in job["calls"]:
            try:
                out.append(enc(ns[job["fn"]](*args)))
            except BaseException as e:
                out.append({"t": "error", "v": type(e).__name__})
    except BaseException as e:
        out = [{"t": "error", "v": type(e).__name__}] * len(job["calls"])
sys.__stdout__.write(json.dumps(out))
"""


def docker_run(job, timeout=30):
    name = f"grade-{uuid.uuid4().hex[:12]}"
    cmd = ["docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--read-only",
           "--memory", "256m", "--memory-swap", "256m", "--cpus", "1", "--pids-limit", "64",
           "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
           IMAGE, "python", "-I", "-c", RUNNER]
    try:
        done = subprocess.run(cmd, input=json.dumps(job), capture_output=True, text=True,
                              encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return None
    if done.returncode in (125, 126, 127):  # Docker itself failed: never fall back to the host
        raise SystemExit("Docker could not start the sandbox: " + done.stderr[:300])
    try:
        return json.loads(done.stdout)
    except ValueError:
        return None


def final_code(outputs, fn):
    """The last fenced block, across all step outputs, that defines the function."""
    found = None
    for text in outputs:
        for block in re.findall(r"```[\w+-]*[ \t]*\n(.*?)```", text, re.DOTALL):
            if re.search(rf"^def {fn}\s*\(", block, re.MULTILINE):
                found = block
    return found


def same_number(a, b):
    try:
        return Decimal(str(a).replace(",", "").replace("₹", "").strip().rstrip(".")) == Decimal(str(b))
    except InvalidOperation:
        return False


def check_call(kind, got, want):
    t, v = got["t"], got["v"]
    if kind == "bool":
        return t == "bool" and v is want
    if kind == "int":
        return t == "int" and v == want
    if kind == "number":
        return t in ("int", "float") and v == want
    return (t == "list" and all(x["t"] == "tuple" for x in v)
            and [[y["v"] for y in x["v"]] for x in v] == want)


def check_answer(expected, final_output):
    lines = re.findall(r"^[\s*`#/]*ANSWER:[ \t]*(.+)$", final_output, re.MULTILINE)
    if not lines:
        return False
    given = dict((k.strip().lower(), v.strip(" `*.")) for k, _, v in
                 (part.partition("=") for part in lines[-1].split(";")))
    return all(same_number(given.get(k, ""), v) if k != "plan" else given.get(k, "").lower() == v.lower()
               for k, v in expected.items())


def grade(task, outputs, run=docker_run):
    result = {"code_ok": False, "answer_ok": None, "reason": ""}
    if task["answer"]:
        result["answer_ok"] = check_answer(task["answer"], outputs[-1] if outputs else "")
    code = final_code(outputs, task["fn"])
    if code is None:
        result["reason"] = "no function in output"
    else:
        calls = [c[0] for c in task["calls"]] + task["reject"]
        got = run({"code": code, "fn": task["fn"], "calls": calls})
        if got is None:
            result["reason"] = "timeout or sandbox output unreadable"
        else:
            wrong = [calls[i] for i, (_, want) in enumerate(task["calls"])
                     if not check_call(task["type"], got[i], want)]
            # an unselected plan must not produce a number
            wrong += [a for a, g in zip(task["reject"], got[len(task["calls"]):]) if g["t"] in ("int", "float")]
            result["code_ok"] = not wrong
            result["reason"] = f"wrong for args {wrong}" if wrong else ""
    if result["answer_ok"] is False:
        result["reason"] = (result["reason"] + "; wrong or missing ANSWER line").strip("; ")
    result["passed"] = result["code_ok"] and result["answer_ok"] is not False
    return result


def reference(task):
    """A correct solution per template, used to test the grader itself."""
    fn, calls = task["fn"], task["calls"]
    if fn == "monthly_budget_covers":
        return f"def {fn}(b):\n    return b >= {calls[1][0][0]}"
    if fn == "monthly_cost":
        plan, base = calls[1][0][0], calls[1][1]
        per = (calls[0][1] - base) // calls[0][0][1]
        return f"def {fn}(p, n):\n    if p != {plan!r}: raise ValueError\n    return {base} + {per} * n"
    if fn == "transform_score":
        base = dict((c[0][0], c[1]) for c in calls)
        k, b, top = (base[3] - base[0]) // 3, base[0], max(base.values())
        return f"def {fn}(x):\n    return max(0, min({top}, {b} + {k} * x))"
    return f"def {fn}():\n    return {[tuple(x) for x in calls[0][1]]!r}"


def broken(task):
    """A plausible wrong solution that the checks must reject."""
    code = reference(task)
    if task["fn"] == "transform_score":
        return re.sub(r"max\(0, min\(\d+, (.+)\)\)$", r"\1", code)  # no clamping
    if task["fn"] == "monthly_budget_covers":
        return code.replace(">=", ">")
    if task["fn"] == "monthly_cost":
        return code.replace("    if p", "    if False and p")
    return f"def {task['fn']}():\n    return []"


def answer_line(task):
    return "ANSWER: " + "; ".join(f"{k}={v}" for k, v in task["answer"].items()) if task["answer"] else ""
