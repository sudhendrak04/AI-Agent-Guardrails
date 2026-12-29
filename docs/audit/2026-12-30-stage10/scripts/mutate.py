"""Small AST mutation tester for the Stage 10 gateway, audit and monitor modules.

Usage (from repo root): python mutate.py OUT.csv
Each mutant is written into a temporary copy of the repo; the existing test
suite runs with -x. Failing tests = killed, passing = survived.
"""

import ast
import copy
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FILES = [f"src/guardrails/{n}.py" for n in ("gateway/admission", "gateway/controlled", "gateway/accounting",
                                          "gateway/approval", "audit/ledger", "monitor/rules")
         if Path(f"src/guardrails/{n}.py").exists()]
SWAP = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
    ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
    ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}  # fmt: skip


def sites(tree):
    """Yield (node_index, kind) for every mutable site."""
    for i, n in enumerate(ast.walk(tree)):
        if isinstance(n, ast.Compare) and type(n.ops[0]) in SWAP:
            yield i, "compare"
        if isinstance(n, ast.BoolOp):
            yield i, "boolop"
            for k in range(len(n.values)):
                yield i, f"dropterm{k}"
        if isinstance(n, ast.If):
            yield i, "negate_if"
            yield i, "if_false"
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            yield i, "drop_not"
        if isinstance(n, ast.Constant) and type(n.value) is int:
            yield i, "int+1"
        if isinstance(n, ast.Constant) and type(n.value) is bool:
            yield i, "bool_flip"


def mutate(tree, index, kind):
    tree = copy.deepcopy(tree)
    n = list(ast.walk(tree))[index]
    line = getattr(n, "lineno", 0)
    if kind == "compare":
        n.ops[0] = SWAP[type(n.ops[0])]()
    elif kind == "boolop":
        n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    elif kind.startswith("dropterm"):
        del n.values[int(kind[8:])]
        if len(n.values) == 1:
            n.values.append(copy.deepcopy(n.values[0]))
    elif kind == "negate_if":
        n.test = ast.UnaryOp(op=ast.Not(), operand=n.test)
    elif kind == "if_false":
        n.test = ast.Constant(value=False)
    elif kind == "drop_not":
        n.op = ast.UAdd()
        replacement = n.operand
        for parent in ast.walk(tree):
            for field, value in ast.iter_fields(parent):
                if value is n:
                    setattr(parent, field, replacement)
                elif isinstance(value, list):
                    value[:] = [replacement if v is n else v for v in value]
    elif kind == "int+1":
        n.value += 1
    elif kind == "bool_flip":
        n.value = not n.value
    return ast.unparse(ast.fix_missing_locations(tree)), line


def run(job):
    num, rel, source, index, kind = job
    code, line = mutate(ast.parse(source), index, kind)
    original = source.splitlines()[line - 1].strip() if line else ""
    with tempfile.TemporaryDirectory() as d:
        for item in ("src", "tests", "docs", "test-lab", "pyproject.toml", "compose.yaml", "Dockerfile"):
            p = Path(item)
            if p.is_dir():
                shutil.copytree(p, Path(d, item), ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy(p, Path(d, item))
        Path(d, rel).write_text(code)
        env = os.environ | {"PYTHONPATH": str(Path(d, "src")) + ":" + str(Path(d, "tests")), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            rc = subprocess.run(
                [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "tests"],
                cwd=d,
                env=env,
                capture_output=True,
                timeout=60,
            ).returncode
            status = {0: "survived", 1: "killed"}.get(rc, f"killed(rc={rc})")
        except subprocess.TimeoutExpired:
            status = "killed(timeout)"
    return num, rel, line, kind, status, original


if __name__ == "__main__":
    jobs = []
    for rel in FILES:
        source = Path(rel).read_text()
        for index, kind in sites(ast.parse(source)):
            jobs.append((len(jobs) + 1, rel, source, index, kind))
    # Control: unmodified (unparsed) sources must pass, else kills are meaningless.
    control = [(0, rel, Path(rel).read_text(), 0, "control") for rel in FILES]
    assert all(run(j)[4] == "survived" for j in control), "control failed"
    print("files:", FILES)
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(run, jobs))
    with open(sys.argv[1], "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "file", "line", "operator", "status", "original_line"])
        w.writerows(rows)
    survived = [r for r in rows if r[4] == "survived"]
    killed = len(rows) - len(survived)
    print(f"mutants={len(rows)} killed={killed} survived={len(survived)}")
    print(f"raw mutation score={100 * killed / len(rows):.1f}%")
    for r in survived:
        print(r[0], r[1].split("/")[-1], r[2], r[3], "|", r[5][:80])
