"""Grades saved outputs with a small tree-walking interpreter. Zero API calls.

Generated code is parsed with ast and interpreted node by node. It is never passed to
exec, eval, compile or a subprocess. Anything outside the subset is UNGRADED.

  python benchmarks\\dev_evaluator.py
"""
import ast
import builtins
import hashlib
import json
import math
import re
import statistics
import string
from pathlib import Path

import dev_grader as G

HERE = Path(__file__).parent
MAX_CODE, MAX_STEPS, MAX_DEPTH, MAX_SIZE, MAX_BITS = 20_000, 200_000, 40, 10_000, 200


class Unsupported(Exception):
    """Outside the subset, or over a limit: the run is UNGRADED."""


class Raised(Exception):
    """An exception raised by the interpreted program."""

    def __init__(self, kind, message=""):
        super().__init__(message)
        self.kind, self.message = kind, message

    def __str__(self):
        return self.message


class Signal(Exception):
    def __init__(self, what, value=None):
        self.what, self.value = what, value


EXCEPTIONS = {n: getattr(builtins, n) for n in (
    "Exception", "ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError",
    "ArithmeticError", "LookupError", "UnboundLocalError", "NameError", "AttributeError", "OverflowError")}
TYPES = {"int": int, "float": float, "str": str, "bool": bool, "list": list, "tuple": tuple,
         "dict": dict, "set": set}
FUNCS = {f.__name__: f for f in (min, max, round, abs, len, sorted, sum, any, all, enumerate, zip,
                                 range, isinstance, print)}
METHODS = {str: {"title", "lower", "strip"}, list: {"append", "sort"}, dict: {"get", "items"}}
BINARY = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
          ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
          ast.Pow: lambda a, b: a ** b}
COMPARE = {ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b, ast.Lt: lambda a, b: a < b,
           ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b,
           ast.Is: lambda a, b: a is b, ast.IsNot: lambda a, b: a is not b,
           ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
FORMAT_SPEC = re.compile(r"^,?(\.\d)?[fd]?$")


def sized(value):
    if isinstance(value, (str, list, tuple, dict, set)) and len(value) > MAX_SIZE:
        raise Unsupported("collection limit")
    if type(value) is int and value.bit_length() > MAX_BITS:
        raise Unsupported("number limit")
    return value


class Function:
    def __init__(self, interp, node, scope):
        self.interp, self.node, self.scope = interp, node, scope
        args = node.args
        if args.vararg or args.kwarg or args.posonlyargs or getattr(node, "decorator_list", None):
            raise Unsupported("function signature")
        self.names = [a.arg for a in args.args]
        self.kwonly = [a.arg for a in args.kwonlyargs]
        self.defaults = dict(zip(self.names[len(self.names) - len(args.defaults):],
                                 [interp.eval(d, scope) for d in args.defaults]))
        self.defaults.update({a.arg: interp.eval(d, scope) for a, d in
                              zip(args.kwonlyargs, args.kw_defaults) if d is not None})
        body = node.body if isinstance(node.body, list) else []
        self.locals = {n.id for s in body for n in ast.walk(s)
                       if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}

    def __call__(self, *args, **kwargs):
        if len(args) > len(self.names) or set(kwargs) - set(self.names + self.kwonly):
            raise Raised("TypeError", "bad arguments")
        bound = dict(zip(self.names, args))
        if set(bound) & set(kwargs):
            raise Raised("TypeError", "duplicate argument")
        bound.update(kwargs)
        for name in self.names + self.kwonly:
            if name not in bound:
                if name not in self.defaults:
                    raise Raised("TypeError", "missing argument")
                bound[name] = self.defaults[name]
        scope = Scope(bound, self.scope, self.locals | set(bound))
        interp = self.interp
        interp.depth += 1
        if interp.depth > MAX_DEPTH:
            raise Unsupported("recursion limit")
        try:
            if isinstance(self.node, ast.Lambda):
                return interp.eval(self.node.body, scope)
            interp.block(self.node.body, scope)
        except Signal as signal:
            if signal.what != "return":
                raise Unsupported("loop control outside a loop")
            return signal.value
        finally:
            interp.depth -= 1


class Scope:
    def __init__(self, values, parent=None, local_names=()):
        self.values, self.parent, self.local_names = values, parent, set(local_names)

    def get(self, name):
        scope = self
        while scope:
            if name in scope.values:
                return scope.values[name]
            if name in scope.local_names:
                raise Raised("UnboundLocalError", name)
            scope = scope.parent
        if name in TYPES:
            return TYPES[name]
        if name in FUNCS:
            return FUNCS[name]
        if name in EXCEPTIONS:
            return EXCEPTIONS[name]
        if name == "__name__":
            return "sandbox"
        if name in dir(builtins):
            raise Unsupported(f"built-in {name}")
        raise Raised("NameError", name)


class Interpreter:
    def __init__(self):
        self.steps, self.depth, self.handling = 0, 0, []

    def tick(self):
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise Unsupported("operation limit")

    def block(self, statements, scope):
        for statement in statements:
            self.exec_(statement, scope)

    def exec_(self, node, scope):
        self.tick()
        kind = type(node)
        if kind is ast.Expr:
            self.eval(node.value, scope)
        elif kind is ast.Return:
            raise Signal("return", None if node.value is None else self.eval(node.value, scope))
        elif kind in (ast.Assign, ast.AnnAssign):
            if node.value is not None:
                value = self.eval(node.value, scope)
                for target in (node.targets if kind is ast.Assign else [node.target]):
                    self.assign(target, value, scope)
        elif kind is ast.AugAssign:
            if not isinstance(node.target, ast.Name) or type(node.op) not in BINARY:
                raise Unsupported("augmented assignment")
            old = scope.get(node.target.id)
            if isinstance(old, (list, set, dict)):
                raise Unsupported("in-place collection operator")
            scope.values[node.target.id] = self.binary(node.op, old, self.eval(node.value, scope))
        elif kind is ast.If:
            self.block(node.body if self.eval(node.test, scope) else node.orelse, scope)
        elif kind is ast.For:
            for item in self.iterate(self.eval(node.iter, scope)):
                self.assign(node.target, item, scope)
                try:
                    self.block(node.body, scope)
                except Signal as signal:
                    if signal.what == "break":
                        break
                    if signal.what != "continue":
                        raise
            else:
                self.block(node.orelse, scope)
        elif kind in (ast.Break, ast.Continue):
            raise Signal(kind.__name__.lower())
        elif kind is ast.FunctionDef:
            if node.decorator_list:
                raise Unsupported("decorator")
            scope.values[node.name] = Function(self, node, scope)
        elif kind is ast.Raise:
            self.raise_(node, scope)
        elif kind is ast.Try:
            self.try_(node, scope)
        elif kind in (ast.Import, ast.ImportFrom):
            self.import_(node, scope)
        elif kind is not ast.Pass:
            raise Unsupported(kind.__name__)

    def import_(self, node, scope):
        if isinstance(node, ast.ImportFrom):
            if node.module == "typing":
                return
            if node.module == "math" and all(a.name in ("ceil", "floor") for a in node.names):
                for alias in node.names:
                    scope.values[alias.asname or alias.name] = getattr(math, alias.name)
                return
        else:
            for alias in node.names:
                if alias.name == "math":
                    scope.values[alias.asname or "math"] = math
                elif alias.name != "typing":
                    raise Unsupported(f"import {alias.name}")
            return
        raise Unsupported(f"import {node.module}")

    def raise_(self, node, scope):
        if node.exc is None:
            if self.handling:
                raise self.handling[-1]
            raise Unsupported("bare raise")
        value = self.eval(node.exc, scope)
        if value in EXCEPTIONS.values():
            raise Raised(value.__name__)
        if isinstance(value, Raised):
            raise value
        raise Unsupported("raise of a non-exception")

    def try_(self, node, scope):
        if node.finalbody:
            raise Unsupported("finally")
        try:
            self.block(node.body, scope)
        except Raised as error:
            for handler in node.handlers:
                wanted = EXCEPTIONS["Exception"] if handler.type is None else self.eval(handler.type, scope)
                wanted = wanted if isinstance(wanted, tuple) else (wanted,)
                if not all(w in EXCEPTIONS.values() for w in wanted):
                    raise Unsupported("exception type")
                if issubclass(EXCEPTIONS[error.kind], wanted):
                    if handler.name:
                        scope.values[handler.name] = error
                    self.handling.append(error)
                    try:
                        self.block(handler.body, scope)
                    finally:
                        self.handling.pop()
                    return
            raise
        else:
            self.block(node.orelse, scope)

    def assign(self, target, value, scope):
        if isinstance(target, ast.Name):
            scope.values[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)):
            items = list(self.iterate(value))
            if len(items) != len(target.elts):
                raise Raised("ValueError", "unpack")
            for element, item in zip(target.elts, items):
                self.assign(element, item, scope)
        else:
            raise Unsupported("assignment target")

    def iterate(self, value):
        if not isinstance(value, (str, list, tuple, dict, set, range, enumerate, zip,
                                  type({}.items()))):
            raise Raised("TypeError", "not iterable")
        for count, item in enumerate(value):
            self.tick()
            if count >= MAX_SIZE:
                raise Unsupported("iteration limit")
            yield item

    def binary(self, op, left, right):
        kind = type(op)
        if kind not in BINARY:
            raise Unsupported(kind.__name__)
        containers = (str, list, tuple)
        if kind is ast.Mod and isinstance(left, str):
            raise Unsupported("% formatting")
        if kind is ast.Mult and (isinstance(left, containers) or isinstance(right, containers)):
            raise Unsupported("sequence repetition")
        if kind is ast.Pow and (not isinstance(right, (int, float)) or abs(right) > 100
                                or not isinstance(left, (int, float)) or abs(left) > 10 ** 9):
            raise Unsupported("power limit")
        try:
            return sized(BINARY[kind](left, right))
        except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
            raise Raised(type(exc).__name__, str(exc))

    def eval(self, node, scope):
        self.tick()
        kind = type(node)
        if kind is ast.Constant:
            if not isinstance(node.value, (bool, int, float, str, type(None))):
                raise Unsupported("constant type")
            return sized(node.value)
        if kind is ast.Name:
            return scope.get(node.id)
        if kind is ast.BinOp:
            return self.binary(node.op, self.eval(node.left, scope), self.eval(node.right, scope))
        if kind is ast.UnaryOp:
            value = self.eval(node.operand, scope)
            if isinstance(node.op, ast.Not):
                return not value
            if type(value) not in (int, float, bool) or isinstance(node.op, ast.Invert):
                raise Unsupported("unary operator")
            return -value if isinstance(node.op, ast.USub) else +value
        if kind is ast.BoolOp:
            for part in node.values:
                value = self.eval(part, scope)
                if bool(value) is isinstance(node.op, ast.Or):
                    break
            return value
        if kind is ast.Compare:
            left = self.eval(node.left, scope)
            for op, part in zip(node.ops, node.comparators):
                right = self.eval(part, scope)
                try:
                    if not COMPARE[type(op)](left, right):
                        return False
                except TypeError as exc:
                    raise Raised("TypeError", str(exc))
                left = right
            return True
        if kind is ast.IfExp:
            return self.eval(node.body if self.eval(node.test, scope) else node.orelse, scope)
        if kind in (ast.List, ast.Tuple, ast.Set):
            items = [self.eval(e, scope) for e in node.elts]
            return sized({ast.List: list, ast.Tuple: tuple, ast.Set: set}[kind](items))
        if kind is ast.Dict:
            if None in node.keys:
                raise Unsupported("dict unpacking")
            return {self.eval(k, scope): self.eval(v, scope) for k, v in zip(node.keys, node.values)}
        if kind is ast.Subscript:
            value = self.eval(node.value, scope)
            if not isinstance(value, (str, list, tuple, dict)):
                raise Raised("TypeError", "not subscriptable")
            if isinstance(node.slice, ast.Slice):
                index = slice(*[None if p is None else self.eval(p, scope)
                                for p in (node.slice.lower, node.slice.upper, node.slice.step)])
            else:
                index = self.eval(node.slice, scope)
            try:
                return value[index]
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                raise Raised(type(exc).__name__, str(exc))
        if kind in (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp):
            out = []
            self.comprehend(node, 0, Scope({}, scope), out)
            if kind is ast.DictComp:
                return dict(out)
            return set(out) if kind is ast.SetComp else out
        if kind is ast.Lambda:
            return Function(self, node, scope)
        if kind is ast.JoinedStr:
            return sized("".join(self.eval(v, scope) for v in node.values))
        if kind is ast.FormattedValue:
            value = self.eval(node.value, scope)
            spec = "" if node.format_spec is None else self.eval(node.format_spec, scope)
            if not isinstance(value, (bool, int, float, str, type(None), Raised, list, tuple)):
                raise Unsupported("formatting an object")
            if not FORMAT_SPEC.match(spec) or node.conversion not in (-1, ord("r"), ord("s")):
                raise Unsupported("format spec")
            if node.conversion == ord("r"):
                value = repr(value)
            try:
                return sized(format(str(value) if isinstance(value, (Raised, list, tuple)) else value, spec))
            except (TypeError, ValueError) as exc:
                raise Raised(type(exc).__name__, str(exc))
        if kind is ast.Attribute:
            return self.attribute(self.eval(node.value, scope), node.attr)
        if kind is ast.Call:
            return self.call(node, scope)
        raise Unsupported(kind.__name__)

    def comprehend(self, node, index, scope, out):
        if index == len(node.generators):
            if isinstance(node, ast.DictComp):
                out.append((self.eval(node.key, scope), self.eval(node.value, scope)))
            else:
                out.append(self.eval(node.elt, scope))
            sized(out)
            return
        generator = node.generators[index]
        for item in self.iterate(self.eval(generator.iter, scope)):
            self.assign(generator.target, item, scope)
            if all(self.eval(test, scope) for test in generator.ifs):
                self.comprehend(node, index + 1, scope, out)

    def attribute(self, value, name):
        if value is math and name in ("ceil", "floor"):
            return getattr(math, name)
        if name in METHODS.get(type(value), ()):
            return getattr(value, name)
        raise Unsupported(f"attribute .{name}")

    def call(self, node, scope):
        function = self.eval(node.func, scope)
        if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
            raise Unsupported("argument unpacking")
        args = [self.eval(a, scope) for a in node.args]
        kwargs = {k.arg: self.eval(k.value, scope) for k in node.keywords}
        if isinstance(function, Function):
            return function(*args, **kwargs)
        if function in EXCEPTIONS.values():
            return Raised(function.__name__, str(args[0]) if args and isinstance(args[0], str) else "")
        if function is print:
            return None
        allowed = list(FUNCS.values()) + list(TYPES.values()) + [math.ceil, math.floor]
        owner = getattr(function, "__self__", None)
        method = type(owner) in METHODS and getattr(function, "__name__", "") in METHODS[type(owner)]
        if not method and function not in allowed:
            raise Unsupported("call target")
        if function is range and any(not isinstance(a, int) or abs(a) > MAX_SIZE for a in args):
            raise Unsupported("range limit")
        if function is isinstance:
            kinds = args[1] if isinstance(args[1], tuple) else (args[1],)
            if not all(k in TYPES.values() for k in kinds):
                raise Unsupported("isinstance target")
        if method and function.__name__ == "append" and len(owner) >= MAX_SIZE:
            raise Unsupported("collection limit")
        if "key" in kwargs or function in (sorted, min, max, sum, any, all, enumerate, zip):
            args = [list(self.iterate(a)) if isinstance(a, (enumerate, zip, range)) else a for a in args]
        try:
            return sized(function(*args, **kwargs))
        except (TypeError, ValueError, KeyError, ZeroDivisionError, OverflowError, AttributeError) as exc:
            raise Raised(type(exc).__name__, str(exc))


def encode(value):
    if isinstance(value, (list, tuple)):
        return {"t": type(value).__name__, "v": [encode(x) for x in value]}
    plain = isinstance(value, (bool, int, float, str, type(None)))
    return {"t": type(value).__name__, "v": value if plain else "object"}


def run(job):
    """Same contract as G.docker_run: one encoded result per call."""
    if len(job["code"]) > MAX_CODE:
        raise Unsupported("code size limit")
    try:
        tree = ast.parse(job["code"])
    except (SyntaxError, ValueError) as exc:
        return [{"t": "error", "v": type(exc).__name__}] * len(job["calls"])
    except (RecursionError, MemoryError):
        raise Unsupported("parser limit")
    interp, module = Interpreter(), Scope({})
    results = []
    try:
        try:
            interp.block(tree.body, module)
            function = module.get(job["fn"])
        except (Raised, Signal) as exc:
            return [{"t": "error", "v": getattr(exc, "kind", "Signal")}] * len(job["calls"])
        for args in job["calls"]:
            interp.steps = interp.depth = 0
            if not isinstance(function, Function):
                raise Unsupported("target is not a function")
            try:
                results.append(encode(function(*args)))
            except Raised as exc:
                results.append({"t": "error", "v": exc.kind})
    except RecursionError:
        raise Unsupported("recursion limit")
    return results


def classify(task, record):
    """correct | incorrect_answer | execution_error | missing_function | crash | ungraded"""
    if record["crash"]:
        return "crash", record["crash"][:100]
    code = G.final_code(record["outputs"], task["fn"])
    if code is None:
        return "missing_function", "no fenced block defines the function"
    answer_ok = None if not task["answer"] else G.check_answer(task["answer"], record["outputs"][-1])
    seen = []

    def capture(job):
        seen.extend(run(job))
        return seen

    try:
        graded = G.grade(task, record["outputs"], capture)
    except Unsupported as exc:
        if answer_ok is False:  # fails whatever the code does
            return "incorrect_answer", f"wrong or missing ANSWER line (code not graded: {exc})"
        return "ungraded", str(exc)
    if graded["passed"]:
        return "correct", ""
    errors = [g["v"] for g in seen[:len(task["calls"])] if g["t"] == "error"]
    if errors:
        return "execution_error", f"{sorted(set(errors))}: {graded['reason']}"
    return "incorrect_answer", graded["reason"]


def main():
    results_dir = HERE / "results"
    source = results_dir / "dev_runs.json"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    records = json.loads(source.read_text(encoding="utf-8"))
    tasks = {t["id"]: t for t in json.loads((HERE / "dev_tasks.json").read_text(encoding="utf-8"))}
    graded = {k: dict(zip(("status", "reason"), classify(tasks[r["id"]], r))) for k, r in records.items()}
    order = ("correct", "incorrect_answer", "execution_error", "missing_function", "crash", "ungraded")
    summary = {}
    for system in ("original", "current"):
        keys = [k for k, r in records.items() if r["system"] == system]
        count = {s: sum(graded[k]["status"] == s for k in keys) for s in order}
        n, ok, unknown = len(keys), count["correct"], count["ungraded"]
        usage = [c["usage"] for k in keys for c in records[k]["calls"]]
        times = sorted(records[k]["latency"] for k in keys)
        summary[system] = {
            "attempts": n, **count, "failed": n - ok - unknown,
            "rate_ungraded_as_fail": 100 * ok / n, "rate_best": 100 * (ok + unknown) / n,
            "llm_calls": len(usage), "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
            "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
            "latency_median_s": statistics.median(times), "latency_p90_s": times[int(0.9 * (n - 1))]}
    old, new = summary["original"], summary["current"]

    def gain(a, b):
        return {"points": round(b - a, 1), "relative_percent": round((b - a) / a * 100, 1) if a else None}

    comparison = {
        "ungraded_as_fail": gain(old["rate_ungraded_as_fail"], new["rate_ungraded_as_fail"]),
        "worst_for_current": gain(old["rate_best"], new["rate_ungraded_as_fail"]),
        "best_for_current": gain(old["rate_ungraded_as_fail"], new["rate_best"])}
    per_task = {tid: {s: f"{sum(graded[k]['status'] == 'correct' for k, r in records.items() if r['system'] == s and r['id'] == tid)}/3"
                      for s in ("original", "current")} for tid in tasks}
    report = {"source_sha256": digest, "summary": summary, "comparison": comparison, "per_task": per_task,
              "runs": graded}
    (results_dir / "dev_evaluation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    rows = ["attempts", *order, "failed", "rate_ungraded_as_fail", "rate_best", "llm_calls",
            "input_tokens", "output_tokens", "latency_median_s", "latency_p90_s"]
    lines = ["# Development evaluation (restricted interpreter)", "",
             f"Source `dev_runs.json` SHA-256: `{digest}`", "", "| Metric | Original | Current |", "|---|---:|---:|"]
    lines += [f"| {m} | {round(old[m], 1)} | {round(new[m], 1)} |" for m in rows]
    lines += ["", "| Comparison (current - original) | Points | Relative % |", "|---|---:|---:|"]
    lines += [f"| {k} | {v['points']} | {v['relative_percent']} |" for k, v in comparison.items()]
    lines += ["", "| Task | Original | Current |", "|---|---:|---:|"]
    lines += [f"| {t} | {v['original']} | {v['current']} |" for t, v in per_task.items()]
    lines += ["", "## Runs that did not pass", ""]
    lines += [f"- {k}: {v['status']}: {v['reason']}" for k, v in graded.items() if v["status"] != "correct"]
    lines += ["", "Development set only: 4 task templates with 5 parameter sets and 3 trials each, "
              "so runs are not independent. This is not a general performance estimate."]
    (results_dir / "dev_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
