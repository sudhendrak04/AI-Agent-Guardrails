"""Disable one rejection at a time and count corpus cases that become permitted."""

import ast
import csv
import sys
import types

import corpus

import guardrails.policy.engine as engine

source = open(engine.__file__).read()


def reasons(node):
    for stmt in node.body:
        if isinstance(stmt, ast.Return) and getattr(stmt.value, "func", None) is not None:
            if getattr(stmt.value.func, "id", "") == "decide":
                yield stmt.value.args[0]


def ablate(position):
    tree = ast.parse(source)
    ifs = [n for n in ast.walk(tree) if isinstance(n, ast.If) and list(reasons(n))]
    name = ast.unparse(next(reasons(ifs[position])))
    line = ifs[position].lineno
    ifs[position].test = ast.Constant(False)
    mod = types.ModuleType("guardrails.policy.engine_ablated")
    mod.__package__ = "guardrails.policy"
    exec(compile(ast.fix_missing_locations(tree), "ablated", "exec"), mod.__dict__)
    # keep the original record classes so corpus objects remain valid
    mod.Decision = engine.Decision
    return name, line, mod.authorize


rows = []
total = sum(isinstance(n, ast.If) and bool(list(reasons(n))) for n in ast.walk(ast.parse(source)))
for i in range(total):
    name, line, fn = ablate(i)
    res = corpus.run(fn)
    leaked = [r[0] for r in res if r[2] == "block" and r[3] == "permit"]
    crashed = [r[0] for r in res if r[4] == "EXCEPTION"]
    rows.append((name, line, len(leaked), " ".join(leaked), len(crashed)))
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["check", "line", "false_allows", "case_ids", "exceptions"])
    w.writerows(rows)
for r in rows:
    print(f"{r[0]:45.45} L{r[1]} leaks={r[2]} exc={r[4]} {r[3][:60]}")
