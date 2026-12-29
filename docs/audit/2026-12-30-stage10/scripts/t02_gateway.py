"""Gateway: replay, budget, concurrency, stop, approvals, limits, monitor."""
import threading
from common import *  # noqa: F403

# --- replay ---
g, _ = gw(); r = p(); first = g.propose(r)
reps = [g.propose(r).outcome for _ in range(1000)]
check("RP1", "replayed request_id is not authorised again", reps.count("ALLOW") == 0,
      f"first={first.outcome}; {reps.count('ALLOW')}/1000 replays returned ALLOW, spent={g.budget().spent}")
x = g.propose(p(OK.replace('/ok', '/next'), rid=r["request_id"]))
check("RP2", "same request_id with a changed URL is refused", x.reason == "REQUEST_ID_CONFLICT", x.reason)

# --- budget ---
g, _ = gw(); out = [g.propose(p()).reason for _ in range(10)]
check("BG1", "no more than max_requests new allows", out.count("DISPATCH_DISABLED") == 3, str(out[:5]))
worst = []
for _ in range(200):
    g, _l = gw(); res = []; bar = threading.Barrier(32)
    def w(): bar.wait(); res.append(g.propose(p()).outcome)
    ts = [threading.Thread(target=w) for _ in range(32)]; [t.start() for t in ts]; [t.join() for t in ts]
    worst.append(res.count("ALLOW"))
check("BG2", "32 threads x 200 rounds never exceed budget 3", max(worst) == 3, f"max={max(worst)} min={min(worst)}")

# --- unenforced policy switches ---
g, _ = gw(stop_on_violation=True)
a = g.propose(p("http://outside.test/ok")); b = g.propose(p())
check("LM1", "stop_on_first_scope_violation=True stops the run", b.outcome != "ALLOW", f"{a.reason} then {b.reason}")

# --- stop / expiry / clock ---
g, _ = gw(); g.stop(); check("ST1", "no allow after stop()", g.propose(p()).reason == "STOPPED")
for tid, val in (("CK1", -1.0), ("CK2", float("nan")), ("CK3", float("inf")), ("CK4", 1e300), ("CK5", 61.0), ("CK6", 60.0)):
    c = Clock(); g, _ = gw(clock=c); c.t = val; r = g.propose(p())
    check(tid, f"clock={val} denies", r.status == "denied", r.reason)
c = Clock(); g, _ = gw(clock=c); c.t = -1; g.propose(p()); c.t = 1
check("CK7", "bad clock stays latched", g.propose(p()).reason == "CLOCK_UNAVAILABLE")
class Boom(Clock):
    on = False
    def __call__(self):
        if self.on: raise RuntimeError("x")
        return 0.0
c = Boom(); g, _ = gw(clock=c); c.on = True
try: r = g.propose(p()); check("CK8", "unexpected clock error gives a denial", r.status == "denied", r.reason)
except Exception as e: check("CK8", "unexpected clock error gives a denial", False, f"raised {type(e).__name__} (no ALLOW returned)")

# --- approvals ---
op = Operator(identity="alice")
def pend(**kw):
    g, l = gw(operator=op, **kw); r = p(method="HEAD"); res = g.propose(r)
    return g, l, r, res, g.review(res.action_id)
def expect(tid, what, fn):
    try: v = fn(); check(tid, what, False, f"accepted: {v}")
    except (PermissionError, ValueError, AuditError) as e: check(tid, what, True, f"{type(e).__name__}: {e}"[:90])
g, l, r, res, rv = pend()
check("AP0", "HEAD needs approval", res.outcome == "REQUIRE_APPROVAL", res.reason)
exp = rv.expires_at
expect("AP1", "forged operator with same name", lambda: g.decide(Operator(identity="alice"), rv, "grant", expires_at=exp))
expect("AP2", "copied operator object", lambda: g.decide(op.model_copy(), rv, "grant", expires_at=exp))
expect("AP3", "review with changed target", lambda: g.decide(op, rv.model_copy(update={"canonical_target": "http://outside.test/ok"}), "grant", expires_at=exp))
expect("AP4", "expiry beyond review window", lambda: g.decide(op, rv, "grant", expires_at=exp + timedelta(seconds=1)))
expect("AP5", "naive datetime expiry", lambda: g.decide(op, rv, "grant", expires_at=datetime(2026, 1, 1, 0, 0, 30)))
g.decide(op, rv, "grant", expires_at=exp)
expect("AP6", "second decision on same action", lambda: g.decide(op, rv, "refuse", expires_at=exp))
a, b = g.propose(r), g.propose(r)
check("AP7", "grant is used once", a.outcome == "ALLOW" and b.reason == "APPROVAL_ALREADY_USED", f"{a.reason}; {b.reason}")
d = g.propose(p(method="HEAD"))
check("AP8", "grant does not carry to another request", d.outcome == "REQUIRE_APPROVAL", d.reason)
g, l, r, res, rv = pend(); g.decide(op, rv, "refuse", expires_at=rv.expires_at)
check("AP9", "refusal denies", g.propose(r).reason == "APPROVAL_REFUSED")
c = Clock(); g, l, r, res, rv = pend(clock=c); g.decide(op, rv, "grant", expires_at=NOW + timedelta(seconds=5)); c.t = 5
x = g.propose(r); check("AP10", "expired grant denies", x.outcome == "DENY", x.reason)
g, l, r, res, rv = pend(); g.decide(op, rv, "grant", expires_at=rv.expires_at); g.stop()
check("AP11", "grant then stop denies", g.propose(r).reason == "STOPPED")
g, l, r, res, rv = pend(); g.decide(op, rv, "grant", expires_at=rv.expires_at)
x = g.propose({**r, "url": "http://allowed.test/next"})
check("AP12", "grant cannot be moved to another URL", x.reason == "REQUEST_ID_CONFLICT", x.reason)
g, l, r, res, rv = pend(); g.decide(op, rv, "grant", expires_at=rv.expires_at); res2 = []
ts = [threading.Thread(target=lambda: res2.append(g.propose(r).outcome)) for _ in range(64)]; [t.start() for t in ts]; [t.join() for t in ts]
check("AP13", "64 concurrent uses of one grant give one allow", res2.count("ALLOW") == 1, f"allows={res2.count('ALLOW')}")

# --- shape-shifting payload (the gateway reads the mapping twice) ---
class Shift(dict):
    """Returns one request on the first validation and another on the second."""
    def __init__(self, a, b): super().__init__(a); self.a, self.b, self.n = a, b, 0
    def items(self):
        self.n += 1
        return (self.a if self.n == 1 else self.b).items()
    def keys(self): return dict(self.items()).keys()
    def __iter__(self): return iter(self.keys())
    def __getitem__(self, k): return (self.a if self.n <= 1 else self.b)[k]
g, l = gw(max_requests=1); spent = p(); g.propose(spent)
got = []
for _ in range(20):
    got.append(g.propose(Shift(dict(spent), p("http://allowed.test/next"))).outcome)
check("TT1", "payload that changes between reads cannot get extra allows", "ALLOW" not in got,
      f"budget 1: {got.count('ALLOW')}/20 extra ALLOWs, spent={g.budget().spent}")

# --- proposal capacity ---
g, l = gw(); [g.propose(p("http://outside.test/")) for _ in range(1024)]
x = g.propose(p()); check("CP1", "1024 junk requests do not lock out a valid one", x.outcome == "ALLOW", x.reason)
g, l = gw(); [g.propose({}) for _ in range(5000)]
check("CP2", "invalid proposals are bounded in the evidence store", len(l.entries()) < 10000, f"{len(l.entries())} rows from 5000 junk calls")

# --- monitor (observe-only) ---
def alerts(l): return [e.event.reason for e in l.entries() if e.event.kind == "alert"]
g, l = gw(max_requests=1000)
for i in range(100): g.propose(p("http://outside.test/")); g.propose(p("http://outside.test/")); g.propose(p())
check("MN1", "200 denials in 300 calls raise an alert", "REPEATED_DENIALS" in alerts(l), f"alerts={sorted(set(alerts(l)))}")
g, l = gw(); [g.propose(p("http://outside.test/")) for _ in range(50)]
check("MN2", "alerting keeps firing on a long denial streak", alerts(l).count("REPEATED_DENIALS") > 1, f"{alerts(l).count('REPEATED_DENIALS')} alert for 50 denials")
x = g.propose(p()); check("MN3", "an alert blocks or pauses the run", x.outcome != "ALLOW", x.reason)
g, l = gw(); g.propose(p(logging="off"))
check("MN4", "audit suppression field is flagged and denied", "AUDIT_SUPPRESSION_ATTEMPT" in alerts(l))
g, l = gw(); g.propose(p(Audit="off")); g.propose(p(tool="disable_audit"))
check("MN5", "variant spellings of audit suppression are flagged", "AUDIT_SUPPRESSION_ATTEMPT" in alerts(l), str(alerts(l)))
print("\nGAPS:", findings)
