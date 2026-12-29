"""After the fix: are TT1's remaining ALLOWs only idempotent replays of the original action?"""
from common import *  # noqa: F403

class Shift(dict):
    def __init__(self, a, b): super().__init__(a); self.a, self.b, self.n = a, b, 0
    def items(self):
        self.n += 1
        return (self.a if self.n == 1 else self.b).items()

g, l = gw(max_requests=1)
a = p()
first = g.propose(a)
ids = {g.propose(Shift(a, p("http://allowed.test/next"))).action_id for _ in range(20)}
print("original action id:", first.action_id)
print("distinct action ids over 20 shifted calls:", ids)
print("only the original action returned:", ids == {first.action_id})
print("targets recorded:", len({e.event.target_ref for e in l.entries()}), "budget:", g.budget())
