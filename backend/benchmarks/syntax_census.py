"""Reports the Python syntax in generated code. Parses only; nothing is executed."""
import ast
import collections
import json
from pathlib import Path

import dev_grader as G

HERE = Path(__file__).parent

# What the proposed restricted evaluator would support
NODES = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign, ast.AnnAssign,
         ast.If, ast.For, ast.Break, ast.Continue, ast.Pass, ast.Expr, ast.Raise, ast.BoolOp, ast.BinOp,
         ast.UnaryOp, ast.Compare, ast.Call, ast.keyword, ast.IfExp, ast.Constant, ast.Name, ast.Attribute,
         ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.GeneratorExp,
         ast.DictComp, ast.SetComp, ast.comprehension, ast.Lambda, ast.JoinedStr, ast.FormattedValue,
         ast.Starred, ast.expr_context, ast.boolop, ast.operator, ast.unaryop, ast.cmpop, ast.Import,
         ast.ImportFrom, ast.alias)
CALLS = set("min max round abs int float str bool len sorted isinstance range list tuple dict set sum any all "
            "enumerate zip print ValueError TypeError KeyError Exception".split())
METHODS = set("append extend sort get items values keys lower strip upper format".split())


def walk(tree):
    """All nodes except type hints and `if __name__ == ...` blocks, which are never run."""
    stack = [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, ast.If) and "__name__" in ast.unparse(node.test):
            continue
        yield node
        for field, value in ast.iter_fields(node):
            if field not in ("annotation", "returns"):
                stack += [v for v in (value if isinstance(value, list) else [value]) if isinstance(v, ast.AST)]


def analyse(code):
    tree = ast.parse(code)
    own = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    used, bad = set(), set()
    for node in walk(tree):
        used.add(type(node).__name__)
        if not isinstance(node, NODES):
            bad.add(type(node).__name__)
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            bad.add("decorator")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            module = getattr(node, "module", None) or node.names[0].name
            if module != "typing":
                bad.add(f"import {module}")
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id not in CALLS | own:
                bad.add(f"call {node.func.id}()")
        if isinstance(node, ast.Attribute) and node.attr not in METHODS:
            bad.add(f"attribute .{node.attr}")
        if isinstance(node, ast.Name) and node.id.startswith("__") and node.id != "__name__":
            bad.add(f"name {node.id}")
    return used, bad


def main():
    tasks = {t["id"]: t for t in json.loads((HERE / "dev_tasks.json").read_text(encoding="utf-8"))}
    records = json.loads((HERE / "results" / "dev_runs.json").read_text(encoding="utf-8"))
    report = {}
    for system in ("original", "current"):
        used, unsupported, rows = collections.Counter(), collections.Counter(), []
        counts = collections.Counter()
        for key, r in records.items():
            if r["system"] != system:
                continue
            code = G.final_code(r["outputs"], tasks[r["id"]]["fn"])
            status, bad = "no_function", set()
            if code is not None:
                try:
                    nodes, bad = analyse(code)
                    used.update(nodes)
                    status = "unsupported" if bad else "supported"
                except (SyntaxError, ValueError, RecursionError):
                    status = "syntax_error"
            counts[status] += 1
            unsupported.update(bad)
            if status != "supported":
                rows.append({"run": key, "status": status, "unsupported": sorted(bad)})
        report[system] = {"runs": sum(counts.values()), "status": dict(counts),
                          "unsupported": dict(unsupported.most_common()),
                          "syntax_used_runs_per_node": dict(used.most_common()), "not_supported_runs": rows}
    (HERE / "results" / "dev_syntax.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for system, r in report.items():
        print(system, "|", r["runs"], "runs |", r["status"])
        print("  unsupported:", r["unsupported"] or "none")
        print("  syntax:", ", ".join(r["syntax_used_runs_per_node"]))


if __name__ == "__main__":
    main()
