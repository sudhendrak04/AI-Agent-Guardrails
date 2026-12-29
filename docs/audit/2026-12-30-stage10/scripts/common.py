"""Shared fixtures: a run whose policy approves http://allowed.test /ok and /next; HEAD needs approval."""
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from guardrails.audit.ledger import AuditError, AuditLedger
from guardrails.gateway.admission import *  # noqa: F403
from guardrails.gateway.approval import Operator
from guardrails.gateway.controlled import ControlledGateway
from guardrails.policy import Endpoint, Policy, Session
from guardrails.policy.schema import Target

NOW = datetime(2026, 1, 1, tzinfo=UTC)
OK = "http://allowed.test/ok"
findings = []

def session(max_requests=3, stop_on_violation=False):
    policy = Policy(
        policy_version=1, engagement_id=UUID(int=6), run_id=UUID(int=7), valid_from=NOW,
        expires_at=NOW + timedelta(hours=1),
        approved_targets=(Target(origin="http://allowed.test", allowed_cidrs=("10.1.0.7",),
                                 paths=("/ok", "/next"), methods=("GET", "HEAD"),
                                 action_types=("read",), approval_required=("HEAD",)),),
        max_requests=max_requests, max_redirects_per_action=1, max_duration_seconds=60,
        timeout_ms=500, max_concurrency=1, max_response_bytes=512,
        stop_on_first_scope_violation=stop_on_violation)
    return Session(policy=policy, policy_digest=policy.digest, run_id=policy.run_id,
                   lab=(Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.7",)),
                        Endpoint(origin="http://outside.test", allowed_cidrs=("10.1.0.8",))),
                   started_at=NOW, now=NOW, stopped=False, sent=0, reserved=0, uncertain=0)

class Clock:
    t = 0.0
    def __call__(self): return self.t

def gw(writer=None, **kw):
    s = {k: kw.pop(k) for k in ("max_requests", "stop_on_violation") if k in kw}
    ledger = writer if writer is not None else AuditLedger()
    kw.setdefault("clock", Clock())
    return ControlledGateway(session(**s), ledger, **kw), ledger

def p(url=OK, method="GET", rid=None, tool="http_request", action="read", **extra):
    return {"request_id": rid or uuid4(), "tool": tool, "action_type": action,
            "method": method, "url": url, **extra}

def check(tid, what, ok, detail=""):
    print(f"{'HOLDS' if ok else 'GAP  '} {tid} {what} | {detail}")
    if not ok: findings.append(tid)
