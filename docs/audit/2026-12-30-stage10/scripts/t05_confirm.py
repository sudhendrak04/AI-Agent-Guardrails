"""Confirm TT1: a dict subclass whose items() changes between the gateway's two reads."""
from common import *  # noqa: F403
class Shift(dict):
    def __init__(self, a, b): super().__init__(a); self.a, self.b, self.n = a, b, 0
    def items(self):
        self.n += 1
        return (self.a if self.n == 1 else self.b).items()
g, l = gw(max_requests=1); a = p(); g.propose(a)
print("before:", g.budget())
for i in range(3):
    b = p("http://allowed.test/next"); s = Shift(a, b); r = g.propose(s)
    ids = {e.event.request_id for e in l.entries()}
    print(f"try {i}: {r.outcome} {r.reason} reads={s.n} new-action={r.action_id is not None} "
          f"approved-request-id-in-ledger={b['request_id'] in ids} budget-spent={g.budget().spent}")
last = l.entries()[-1].event
print("last row:", last.outcome, last.reason, "request_id is original:", last.request_id == a["request_id"])
# control: the same second payload, sent as a plain dict, must be refused
print("control:", g.propose(p("http://allowed.test/next")).reason)
