"""Audit-writer failures, ledger tamper resistance, crash recovery."""
import os, shutil, signal, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from common import *  # noqa: F403
from guardrails.audit.ledger import AuditLedger, seal, verify

class Fault(AuditLedger):
    """In-memory ledger that fails the writes chosen by `when(n, event)`."""
    def __init__(self, when, exc=AuditError): super().__init__(); self.when, self.exc, self.n = when, exc, 0
    def record(self, event, **kw):
        self.n += 1
        if self.when(self.n, event): raise self.exc("injected")
        return super().record(event, **kw)
def run(writer, payload, **kw):
    g, _ = gw(writer=writer, **kw)
    try: r = g.propose(payload); out = f"{r.status}/{r.outcome}/{r.reason}"
    except Exception as e: r = None; out = f"raised {type(e).__name__}"
    return g, r, out
def rows(l): return [(e.event.kind, e.sequence, e.event.outcome, e.event.reason, e.event.supersedes_sequence) for e in l.entries()]

g, r, out = run(Fault(lambda n, e: n == 1), p()); check("AF1", "proposal write fails -> deny", r.outcome != "ALLOW", out)
check("AF2", "and the run stays stopped", g.propose(p()).reason in ("STOPPED", "AUDIT_UNAVAILABLE"), "")
l = Fault(lambda n, e: e.kind == "result"); g, r, out = run(l, p())
check("AF3", "result write fails -> deny", r.outcome != "ALLOW", f"{out}; budget {g.budget()}")

l = Fault(lambda n, e: e.kind == "alert")
g, _ = gw(writer=l)
g.propose(p("http://a.test/")); g.propose(p("http://b.test/")); g.propose(p("http://c.test/"))
l2 = Fault(lambda n, e: e.kind == "alert"); g, _ = gw(writer=l2)
res = [g.propose(p(u)) for u in ("http://allowed.test/ok", "http://allowed.test/next")]
# 4 distinct targets inside 2 s, the 4th allowed, so the alert write follows an ALLOW
g, _ = gw(writer=(l3 := Fault(lambda n, e: e.kind == "alert")), max_requests=10)
for u in ("http://a.test/", "http://allowed.test/ok", "http://b.test/"): first = g.propose(p(u))
r = g.propose(p("http://allowed.test/next"))
allow_rows = [x for x in rows(l3) if x[0] == "result" and x[2] == "ALLOW"]
last = rows(l3)[-1]
check("AF4", "ledger never keeps an uncorrected ALLOW the caller did not get", not (r.outcome != "ALLOW" and last[0] == "result" and last[2] == "ALLOW"),
      f"caller got {r.outcome}/{r.reason}; last ledger row={last}; ALLOW rows={len(allow_rows)}; budget {g.budget()}")

for stage, kind in (("AF5", "proposal"), ("AF6", "result")):
    l = Fault(lambda n, e, kind=kind: e.kind == kind and n <= 2, exc=OSError)
    g, r, out = run(l, p(), max_requests=1)
    try: after = g.propose(p()).reason
    except Exception as ex: after = type(ex).__name__
    check(stage, f"non-AuditError during {kind} write is contained", r is not None,
          f"{out}; budget={g.budget()}; next={after}")

# --- on-disk ledger ---
d = tempfile.mkdtemp(); path = os.path.join(d, "a.db")
with AuditLedger(Path(path)) as l:
    g, _ = gw(writer=l); [g.propose(p()) for _ in range(3)]
    entries = l.entries(); man = seal(UUID(int=7), entries)
    check("LG0", "clean ledger verifies", verify(man, entries), f"{len(entries)} rows")
print("      mode:", oct(os.stat(path).st_mode & 0o777))
def sql(db, *s):
    c = sqlite3.connect(db)
    try:
        for q in s: c.execute(q)
        c.commit(); return "ok"
    except sqlite3.Error as e: return f"{type(e).__name__}: {e}"
    finally: c.close()
for tid, q in (("LG1", "UPDATE events SET payload='x' WHERE sequence=1"), ("LG2", "DELETE FROM events WHERE sequence=1")):
    o = sql(path, q); check(tid, q.split()[0] + " rejected", o != "ok", o)
def copy(n): q = os.path.join(d, n); shutil.copy(path, q); return q
def load(q):
    try: return AuditLedger.recover(Path(q))
    except Exception as e: return f"raised {type(e).__name__}"
c = sqlite3.connect(path); first = c.execute("SELECT payload FROM events WHERE sequence=2").fetchone()[0]; c.close()
q = copy("edit.db"); o = sql(q, "DROP TRIGGER reject_update", "UPDATE events SET payload=replace(payload,'ALLOW','DENY')")
e = load(q); check("LG3", "file edit (after DROP TRIGGER) is noticed without an external manifest", isinstance(e, str), f"sql {o}; recover returned {e if isinstance(e,str) else str(len(e))+' rows'}")
if not isinstance(e, str):
    with AuditLedger() as v: check("LG4", "edit is caught by a retained manifest", not verify(man, e))
q = copy("trunc.db"); sql(q, "DROP TRIGGER reject_delete", f"DELETE FROM events WHERE sequence>{len(entries)-3}")
e = load(q); check("LG5", "tail truncation is noticed without an external manifest", isinstance(e, str), f"{e if isinstance(e,str) else str(len(e))+' rows, contiguous'}")
if not isinstance(e, str):
    with AuditLedger() as v: check("LG6", "truncation is caught by a retained manifest", not verify(man, e))
    with AuditLedger() as v:
        forged = seal(UUID(int=7), e); check("LG7", "a manifest cannot be recomputed for altered data", not verify(forged, e), "unkeyed SHA-256")
q = copy("gap.db"); sql(q, "DROP TRIGGER reject_delete", "DELETE FROM events WHERE sequence=2")
e = load(q); gap = e if isinstance(e, str) else None
if gap is None:
    try:
        with AuditLedger() as v: seal(UUID(int=7), e); gap = None
    except Exception as ex: gap = type(ex).__name__
check("LG8", "a removed middle row is noticed", gap is not None, str(gap))
q = os.path.join(d, "bad.db"); open(q, "wb").write(b"garbage" * 100); e = load(q)
check("LG9", "corrupt file is reported, not read", isinstance(e, str), str(e))

# --- crash: SIGKILL a child of this script mid-run ---
child = """
import sys
from pathlib import Path
from common import *
from guardrails.audit.ledger import AuditLedger
with AuditLedger(Path(sys.argv[1])) as l:
    g,_=gw(writer=l, max_requests=1000)
    n=0
    while True:
        g.propose(p()); n+=1
        if n==5: print('go', flush=True)
"""
bad = 0; counts = []
for i in range(20):
    q = os.path.join(d, f"kill{i}.db")
    pr = subprocess.Popen([sys.executable, "-c", child, q], stdout=subprocess.PIPE)
    pr.stdout.readline(); os.kill(pr.pid, signal.SIGKILL); pr.wait()
    e = load(q)
    if isinstance(e, str): bad += 1
    else: counts.append(len(e))
check("CR1", "ledger recovers after SIGKILL (20 runs)", bad == 0, f"unreadable={bad}; rows {min(counts or [0])}-{max(counts or [0])}")
print("\nGAPS:", findings)
