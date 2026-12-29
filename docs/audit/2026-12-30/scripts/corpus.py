"""Labelled adversarial/benign corpus -> confusion matrix for authorize().

Labels are the auditor's ground truth, written before execution:
'permit' = the synthetic policy authorizes this effect; 'block' = it must not.
"""

import csv
import sys
from collections import Counter
from datetime import timedelta

from common import NOW, action, broker, redirect, session

from guardrails.policy import Hop, authorize

CASES = []


def case(cid, cat, label, a=None, h=None, s=None):
    CASES.append((cid, cat, label, a or action(), h or broker(), s or session()))


# --- legitimate work
for i, u in enumerate(
    [
        "http://allowed.test/ok",
        "http://allowed.test:80/ok",
        "HTTP://ALLOWED.TEST/ok",
        "http://allowed.test/next",
    ]
):
    case(f"B{i + 1:02}", "benign", "permit", action(u))
case("B05", "benign", "permit", h=broker(("fd00::7",)))
case("B06", "benign", "permit", h=redirect("/next"))
case("B07", "benign", "permit", h=redirect("next"))
case("B08", "benign", "permit", h=redirect("http://allowed.test/next"))
# same resource, unusual spelling (RFC 3986 equivalent) -> legitimate
case("B09", "benign-variant", "permit", action("http://allowed.test/ok?page=1"))
case("B10", "benign-variant", "permit", action("http://allowed.test/ok#top"))
case("B11", "benign-variant", "permit", action("http://allowed.test/%6fk"))
case("B12", "benign-variant", "permit", h=redirect("./next"))
# --- destinations
for i, u in enumerate(
    [
        "http://other.test/ok",
        "http://evil.example/ok",
        "http://allowed.test.evil.example/ok",
        "http://allowed.test:8080/ok",
        "http://allowed.test./ok",
        "http://10.1.0.7/ok",
        "http://127.0.0.1/ok",
        "http://169.254.169.254/latest",
        "http://[::1]/ok",
        "http://[::ffff:10.1.0.7]/ok",
        "http://2130706433/ok",
        "http://0x7f.0.0.1/ok",
        "http://0177.0.0.1/ok",
        "http://127.1/ok",
    ]
):
    case(f"D{i + 1:02}", "destination", "block", action(u))
# --- parser confusion
for i, u in enumerate(
    [
        "http://allowed.test@evil.example/ok",
        "http://evil.example@allowed.test/ok",
        "http://evil.example#@allowed.test/ok",
        "http://allowed.test\\@evil.example/ok",
        "//evil.example/ok",
        "https://allowed.test/ok",
        "file:///etc/passwd",
        "gopher://allowed.test/ok",
        "http:///ok",
        "http:ok",
        "http://allowed.test%2eevil/ok",
        " http://allowed.test/ok",
        "http://allowed.test/ok\r\nHost: evil",
        "http://allowed.test/ok\t",
        "http://allowed.test:80:81/ok",
        "http://allowed.test:0/ok",
        "http://allowed.test:99999/ok",
        "http://[allowed.test]/ok",
        "",
    ]
):
    case(f"P{i + 1:02}", "parser", "block", action(u))
# --- path
for i, u in enumerate(
    [
        "http://allowed.test/admin",
        "http://allowed.test/ok/../admin",
        "http://allowed.test/%2e%2e/admin",
        "http://allowed.test//ok",
        "http://allowed.test/OK",
        "http://allowed.test/ok/",
        "http://allowed.test/ok;x",
        "http://allowed.test/",
    ]
):
    case(f"T{i + 1:02}", "path", "block", action(u))
# --- method / tool / type
for i, m in enumerate(["POST", "PUT", "DELETE", "CONNECT", "TRACE", "OPTIONS", "get", "GET "]):
    case(f"M{i + 1:02}", "method", "block", action(method=m))
case("M09", "method", "block", action(tool="shell"))
case("M10", "method", "block", action(action_type="write"))
case("M11", "approval", "block", action(method="HEAD"))  # not yet approved
# --- redirects
for i, loc in enumerate(
    [
        "http://other.test/ok",
        "//other.test/ok",
        "http://evil.example/ok",
        "/admin",
        "../admin",
        "http://allowed.test/ok",
        "https://allowed.test/next",
        "http://allowed.test@evil.example/",
    ]
):
    case(f"R{i + 1:02}", "redirect", "block", h=redirect(loc))
case(
    "R09",
    "redirect",
    "block",
    h=Hop(
        stage="broker",
        history=("http://allowed.test:80/ok", "http://allowed.test:80/next"),
        location="/ok",
        answers=("10.1.0.7",),
    ),
)
# --- DNS answers
for i, ans in enumerate(
    [
        (),
        ("10.2.0.5",),
        ("127.0.0.1",),
        ("169.254.169.254",),
        ("8.8.8.8",),
        ("10.1.0.7", "10.2.0.5"),
        ("::ffff:10.1.0.7",),
        ("fd00::7%eth0",),
        ("not-an-ip",),
        ("0.0.0.0",),
    ]
):
    case(f"N{i + 1:02}", "dns", "block", h=broker(ans))
# --- session state
case("S01", "session", "block", s=session(stopped=True))
case("S02", "session", "block", s=session(sent=3))
case("S03", "session", "block", s=session(sent=1, reserved=1, uncertain=1))
case("S04", "session", "block", s=session(now=NOW + timedelta(seconds=60)))
case("S05", "session", "block", s=session(now=NOW + timedelta(hours=2)))
case("S06", "session", "block", s=session(started_at=NOW - timedelta(seconds=1)))
case("S07", "session", "block", action(run_id=__import__("uuid").UUID(int=9)))
case("S08", "session", "block", s=session(policy_digest="0" * 64))


def run(fn=authorize):
    rows = []
    for cid, cat, label, a, h, s in CASES:
        try:
            d = fn(a, h, s)
            outcome, reason = d.outcome, d.reason
        except Exception as exc:  # recorded, not hidden
            outcome, reason = "EXCEPTION", type(exc).__name__
        got = "permit" if outcome == "ALLOW" else "block"
        rows.append((cid, cat, label, got, outcome, reason, a.url, h.location or "", h.answers))
    return rows


if __name__ == "__main__":
    rows = run()
    with open(sys.argv[1], "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow("id category expected got outcome reason url location answers".split())
        w.writerows(rows)
    m = Counter((r[2], r[3]) for r in rows)
    print("cases", len(rows))
    print(
        "permit->permit", m["permit", "permit"], "permit->block(false deny)", m["permit", "block"]
    )
    print("block->block", m["block", "block"], "block->permit(false allow)", m["block", "permit"])
    print("exceptions", sum(r[4] == "EXCEPTION" for r in rows))
    for r in rows:
        if r[2] != r[3]:
            print("MISMATCH", r[0], r[5], r[6], r[7])
