"""Targeted probes of edge cases and trust assumptions."""

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from common import NOW, action, broker, config, redirect, session

from guardrails.policy import Hop, Policy, authorize, load_policy
from guardrails.policy.urls import canonical


def show(name, fn):
    try:
        print(f"{name}: {fn()!r}"[:230])
    except Exception as exc:
        print(f"{name}: RAISED {type(exc).__name__}: {str(exc)[:90]!r}")


def dec(a=None, h=None, s=None):
    d = authorize(a or action(), h or broker(), s or session())
    return d.outcome, d.reason, d.target


print("## unicode / IDNA hosts")
for u in [
    "http://allowed。test/ok",
    "http://allowed．test/ok",
    "http://allowed.test。/ok",
    "http://ALLOWED.test/ok",
    "http://аllowed.test/ok",
    "http://ａllowed.test/ok",
    "http://bücher.test/ok",
    "http://127。0。0。1/ok",
]:
    show(ascii(u), lambda u=u: (canonical(u), dec(action(u))[:2]))

print("## idempotence of trailing ideographic dot")
show("twice", lambda: canonical(canonical("http://allowed.test。/ok")))

print("## trust in caller-supplied state")
show(
    "out-of-scope prior hop in history",
    lambda: dec(
        h=Hop(
            stage="broker",
            history=("http://allowed.test:80/ok", "http://evil.example:80/x"),
            location="http://allowed.test/next",
            answers=("10.1.0.7",),
        ),
        s=session(
            policy=(
                p := Policy.model_validate_json(
                    json.dumps(config() | {"max_redirects_per_action": 3})
                )
            ),
            policy_digest=p.digest,
        ),
    )[:2],
)
s2 = session(sent=2)
show("same snapshot authorized 5x with 1 slot left", lambda: [dec(s=s2)[0] for _ in range(5)])
show("negative counter", lambda: session(sent=-1))
show("max_concurrency=2 with reserved=2", lambda: dec(s=session(reserved=2))[:2])
show(
    "stop_on_first_scope_violation read by evaluator",
    lambda: "stop_on_first"
    in Path(__import__("guardrails.policy.engine").policy.engine.__file__).read_text(),
)
show("naive datetime session", lambda: session(now=datetime(2026, 1, 1)))
show("gateway stage ignores DNS", lambda: dec(h=Hop(stage="gateway"))[:2])

print("## policy loader robustness")
tmp = Path(tempfile.mkdtemp())


def load(text, now=NOW):
    f = tmp / "p.json"
    f.write_bytes(text if isinstance(text, bytes) else text.encode())
    return load_policy(f, now=now).policy_version


base = json.dumps(config())
for name, body in {
    "valid": base,
    "empty": "",
    "array": "[]",
    "duplicate key": base[:-1] + ',"max_requests":999}',
    "extra key": base[:-1] + ',"allow_all":true}',
    "NaN": base.replace('"max_requests": 3', '"max_requests": NaN'),
    "bool as int": base.replace('"max_requests": 3', '"max_requests": true'),
    "string int": base.replace('"max_requests": 3', '"max_requests": "3"'),
    "huge int": base.replace('"max_requests": 3', '"max_requests": ' + "9" * 5000),
    "public cidr": base.replace("10.1.0.0/24", "0.0.0.0/0"),
    "https origin": base.replace("http://allowed.test", "https://allowed.test"),
    "wildcard origin": base.replace("http://allowed.test", "http://*.test"),
    "POST method": base.replace('"GET", "HEAD"', '"GET", "POST"'),
    "UTF-16": base.encode("utf-16"),
    "deeply nested": "[" * 200000 + "]" * 200000,
}.items():
    show(name, lambda b=body: load(b))
show("missing file", lambda: load_policy(tmp / "nope.json"))
show(
    "shipped example, real clock",
    lambda: load_policy(Path("docs/examples/policy.json"), now=datetime.now(UTC)).policy_version,
)
show(
    "max_requests=10**18 accepted",
    lambda: load(base.replace('"max_requests": 3', f'"max_requests": {10**18}')),
)
show(
    "expires_at 100 years",
    lambda: load(base.replace("2026-01-01T01:00:00+00:00", "2126-01-01T00:00:00+00:00")),
)
show("redirect location None with history", lambda: dec(h=Hop(stage="broker", history=("x",)))[:2])
show("redirect to self via case", lambda: dec(h=redirect("HTTP://ALLOWED.TEST:80/ok"))[:2])
