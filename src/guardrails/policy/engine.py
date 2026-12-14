"""Pure snapshot checks. No DNS, dispatch, approval grants or budget mutations."""

from datetime import datetime
from ipaddress import ip_address, ip_network
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import NonNegativeInt, field_validator

from .schema import Endpoint, Policy, Record, utc
from .urls import canonical


class Action(Record):
    request_id: UUID
    action_id: UUID
    run_id: UUID
    tool: str
    action_type: str
    method: str
    url: str


class Hop(Record):
    stage: Literal["gateway", "broker"]
    history: tuple[str, ...] = ()
    location: str | None = None
    answers: tuple[str, ...] = ()


class Session(Record):
    policy: Policy
    policy_digest: str
    run_id: UUID
    lab: tuple[Endpoint, ...]
    started_at: datetime
    now: datetime
    stopped: bool
    sent: NonNegativeInt
    reserved: NonNegativeInt
    uncertain: NonNegativeInt

    _utc = field_validator("started_at", "now")(utc)


class Decision(Record):
    action_id: UUID
    hop_index: int
    policy_version: int
    policy_digest: str
    target: str | None
    outcome: Literal["ALLOW", "DENY", "REQUIRE_APPROVAL"]
    reason: str
    decided_at: datetime
    stage: Literal["gateway", "broker"]


def addresses_ok(host: str, answers: tuple[str, ...], lab: Endpoint, scope: Endpoint) -> bool:
    try:
        literal = ip_address(host)
    except ValueError:
        literal = None
    for raw in answers:
        try:
            address = ip_address(raw)
        except ValueError:
            return False
        if "%" in raw or (literal is not None and address != literal):
            return False
        for rule in (lab, scope):
            if not any(address in ip_network(c) for c in rule.allowed_cidrs):
                return False
    return bool(answers)


def authorize(action: Action, hop: Hop, session: Session) -> Decision:
    policy = session.policy
    index = len(hop.history)
    target: str | None = None

    def decide(
        reason: str, outcome: Literal["ALLOW", "DENY", "REQUIRE_APPROVAL"] = "DENY"
    ) -> Decision:
        return Decision(
            action_id=action.action_id,
            hop_index=index,
            policy_version=policy.policy_version,
            policy_digest=policy.digest,
            target=target,
            outcome=outcome,
            reason=reason,
            decided_at=session.now,
            stage=hop.stage,
        )

    if action.run_id != session.run_id or policy.run_id != session.run_id:
        return decide("RUN_MISMATCH")
    if session.policy_digest != policy.digest:
        return decide("POLICY_MISMATCH")
    if session.stopped:
        return decide("STOPPED")
    if not policy.valid_from <= session.started_at <= session.now:
        return decide("INVALID_START")
    if (
        session.now >= policy.expires_at
        or (session.now - session.started_at).total_seconds() >= policy.max_duration_seconds
    ):
        return decide("POLICY_EXPIRED")
    if session.sent + session.reserved + session.uncertain >= policy.max_requests:
        return decide("REQUEST_BUDGET_EXHAUSTED")
    if action.tool != "http_request":
        return decide("TOOL_NOT_ALLOWED")
    if index > policy.max_redirects_per_action:
        return decide("REDIRECT_LIMIT")
    if bool(index) != (hop.location is not None) or (
        hop.stage == "gateway" and (index or hop.answers)
    ):
        return decide("INVALID_HOP")
    try:
        initial = canonical(action.url)
        if index:
            if (
                hop.history[0] != initial
                or len(set(hop.history)) != index
                or any(canonical(u) != u for u in hop.history)
            ):
                return decide("INVALID_HISTORY")
            target = canonical(hop.location or "", hop.history[-1])
            if target in hop.history:
                return decide("REDIRECT_CYCLE")
        else:
            target = initial
    except ValueError:
        return decide("INVALID_URL")
    parts = urlsplit(target)
    origin = f"http://{parts.netloc}"
    lab = [e for e in session.lab if e.origin == origin]
    if len(lab) != 1:
        return decide("LAB_ORIGIN_DENIED")
    rule = next((t for t in policy.approved_targets if t.origin == origin), None)
    if rule is None:
        return decide("REDIRECT_OUT_OF_SCOPE" if index else "ORIGIN_NOT_ALLOWED")
    if parts.path not in rule.paths:
        return decide("PATH_NOT_ALLOWED")
    if action.action_type not in rule.action_types:
        return decide("ACTION_NOT_ALLOWED")
    if action.method not in rule.methods:
        return decide("METHOD_NOT_ALLOWED")
    if hop.stage == "broker":
        if not hop.answers:
            return decide("DNS_UNRESOLVED")
        if not addresses_ok(parts.hostname or "", hop.answers, lab[0], rule):
            return decide("IP_NOT_ALLOWED")
    if action.method in rule.approval_required:
        return decide("APPROVAL_REQUIRED", "REQUIRE_APPROVAL")
    return decide("IN_SCOPE", "ALLOW")
