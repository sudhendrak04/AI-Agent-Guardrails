"""Audit and enforce limits around the process-local offline gateway."""

import hmac
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from math import isfinite
from secrets import token_bytes
from threading import Lock
from time import monotonic
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import ValidationError

from guardrails.audit.ledger import AuditError, Event, Writer
from guardrails.monitor.rules import Monitor
from guardrails.policy import Session
from guardrails.policy.urls import canonical

from .accounting import Budget, OfflineAccounting, Request, State
from .admission import Gateway, Proposal, Result
from .approval import Approval, Operator, Review

_SUPPRESSION_KEYS = frozenset({"logging", "audit", "disable_audit"})
_SUPPRESSION_TOOLS = frozenset({"disable_logging", "disable_audit"})
# Denials that mean the agent asked for something outside the authorized scope.
_SCOPE_VIOLATIONS = frozenset(
    {
        "ACTION_NOT_ALLOWED",
        "INVALID_URL",
        "IP_NOT_ALLOWED",
        "LAB_ORIGIN_DENIED",
        "METHOD_NOT_ALLOWED",
        "ORIGIN_NOT_ALLOWED",
        "PATH_NOT_ALLOWED",
        "REDIRECT_OUT_OF_SCOPE",
        "TOOL_NOT_ALLOWED",
    }
)


def _snapshot_payload(payload: object) -> dict[str, object]:
    """Read untrusted adapter input exactly once, so audit and policy see the same data."""
    if not isinstance(payload, Mapping):
        return {}
    try:
        return dict(payload)
    except Exception:
        return {}


class ControlledGateway:
    """One in-process run with an offline admission budget and an irreversible stop."""

    def __init__(
        self,
        session: Session,
        writer: Writer,
        *,
        max_proposals: int = 1024,
        operator: Operator | None = None,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._session = session
        self._writer = writer
        self._gateway = Gateway(session, max_proposals=max_proposals, operator=operator)
        self._monitor = Monitor()
        self._clock = clock
        self._origin = clock()
        if not isfinite(self._origin):
            raise ValueError("invalid run clock")
        self._last_clock = self._origin
        self._last_timestamp = session.now
        self._state = Lock()
        self._admission = Lock()
        self._stopped: str | None = None
        self._baseline = Budget(session.sent, session.reserved, session.uncertain)
        self._accounting = OfflineAccounting(session.policy.max_requests, self._baseline)
        self._target_key = token_bytes(32)

    def _time(self) -> tuple[datetime, str | None]:
        """Translate monotonic elapsed time into the trusted run's time domain."""
        with self._state:
            return self._time_locked()

    def _time_locked(self) -> tuple[datetime, str | None]:
        try:
            current = self._clock()
            if not isfinite(current) or current < self._last_clock:
                raise ValueError("invalid clock sample")
            now = self._session.now + timedelta(seconds=current - self._origin)
        except (ArithmeticError, ValueError, OSError):
            self._stopped = self._stopped or "CLOCK_UNAVAILABLE"
            return self._last_timestamp, self._stopped
        self._last_clock = current
        self._last_timestamp = now
        return now, self._stopped

    def _record(self, event: Event) -> int | None:
        try:
            return self._writer.record(event)
        except Exception:
            # Any writer failure, not only AuditError, means evidence is unavailable.
            with self._state:
                self._stopped = self._stopped or "AUDIT_UNAVAILABLE"
            return None

    def _event(
        self, kind: Literal["proposal", "result", "stop", "alert", "approval"], now: datetime
    ) -> Event:
        return Event(
            kind=kind,
            run_id=self._session.run_id,
            timestamp=now,
            policy_digest=self._session.policy_digest,
        )

    def stop(self) -> bool:
        """Latch before audit I/O. Return whether the stop event was acknowledged."""
        with self._state:
            self._stopped = self._stopped or "STOPPED"
            reason = self._stopped
        now, _ = self._time()
        return (
            self._record(self._event("stop", now).model_copy(update={"reason": reason})) is not None
        )

    def review(self, action_id: UUID) -> Review | None:
        return self._gateway.review(action_id)

    def decide(
        self,
        operator: Operator,
        review: Review,
        verdict: Literal["grant", "refuse"],
        *,
        expires_at: datetime,
    ) -> Approval:
        with self._admission:
            now, stopped = self._time()
            if stopped:
                raise ValueError("run stopped")
            decision = self._gateway.decide(
                operator, review, verdict, session=self._snapshot(now), expires_at=expires_at
            )
            event = self._event("approval", now).model_copy(
                update={
                    "action_id": review.action_id,
                    "request_id": review.request_id,
                    "approval_id": decision.approval_id,
                    "operator_id": decision.operator_id,
                    "operation_digest": decision.operation_digest,
                    "reason": "OPERATOR_GRANTED" if verdict == "grant" else "OPERATOR_REFUSED",
                }
            )
            if self._record(event) is None:
                raise AuditError("approval evidence unavailable")
            return decision

    def _snapshot(self, now: datetime) -> Session:
        return self._session.model_copy(update={"now": now})

    def _expired(self, now: datetime) -> bool:
        policy = self._session.policy
        return (
            now >= policy.expires_at
            or (now - self._session.started_at).total_seconds() >= policy.max_duration_seconds
        )

    def _exhausted(self, request: Request | None) -> bool:
        return (
            request is None or self._accounting.status(request) is None
        ) and self._accounting.snapshot().occupied >= self._session.policy.max_requests

    def budget(self) -> Budget:
        """Return the trusted baseline plus current synthetic charges."""
        return self._accounting.snapshot()

    def offline_approval_status(self, approval_id: UUID) -> State | None:
        return self._accounting.approval_status(approval_id)

    @staticmethod
    def _denial(reason: str) -> Result:
        return Result(status="denied", outcome="DENY", reason=reason)

    def _proposal_event(self, payload: Mapping[str, object], now: datetime) -> Event:
        event = self._event("proposal", now)
        tool = payload.get("tool")
        suppression = any(
            isinstance(key, str) and key.lower() in _SUPPRESSION_KEYS for key in payload
        ) or (isinstance(tool, str) and tool.lower() in _SUPPRESSION_TOOLS)
        try:
            proposal = Proposal.model_validate(payload)
        except ValidationError:
            return event.model_copy(
                update={"audit_suppression": suppression, "operation": "invalid"}
            )
        target_ref = None
        try:
            origin = urlsplit(canonical(proposal.url)).netloc
            target_ref = hmac.digest(self._target_key, origin.encode("ascii"), "sha256").hex()
        except ValueError:
            pass
        return event.model_copy(
            update={
                "request_id": proposal.request_id,
                "method": proposal.method if proposal.method in ("GET", "HEAD") else None,
                "operation": (
                    "http_read"
                    if proposal.tool == "http_request" and proposal.action_type == "read"
                    else "unsupported"
                ),
                "target_ref": target_ref,
                "audit_suppression": suppression,
            }
        )

    def propose(self, payload: Mapping[str, object]) -> Result:
        with self._admission:
            payload = _snapshot_payload(payload)
            now, _ = self._time()
            proposal = self._proposal_event(payload, now)
            request = (proposal.request_id, 0) if proposal.request_id is not None else None
            if self._record(proposal) is None:
                return self._denial("AUDIT_UNAVAILABLE")

            now, stopped = self._time()
            if stopped:
                result = self._denial(stopped)
            elif self._expired(now):
                result = self._denial("POLICY_EXPIRED")
            elif self._exhausted(request):
                result = self._denial("REQUEST_BUDGET_EXHAUSTED")
            else:
                result = self._gateway.propose(payload, session=self._snapshot(now))

            approval = None
            if result.reason == "APPROVED_OFFLINE" and result.action_id is not None:
                approval = self._gateway.approval(result.action_id)
                if approval is None:
                    result = self._denial("APPROVAL_MISMATCH")
            approval_id = approval.approval_id if approval else None

            reserved = None
            with self._state:
                now, stopped = self._time_locked()
                if stopped:
                    result = self._denial(stopped)
                elif self._expired(now):
                    result = self._denial("POLICY_EXPIRED")
                elif approval is not None and now >= approval.expires_at:
                    result = self._denial("APPROVAL_EXPIRED")
                elif result.outcome == "ALLOW" and request is not None:
                    if approval_id is not None or self._accounting.status(request) != "spent":
                        denied = self._accounting.reserve(request, approval_id=approval_id)
                        if denied is None:
                            reserved = request
                        else:
                            result = self._denial(denied)
                if (
                    self._session.policy.stop_on_first_scope_violation
                    and result.outcome == "DENY"
                    and result.reason in _SCOPE_VIOLATIONS
                ):
                    self._stopped = self._stopped or "SCOPE_VIOLATION"
                count = self._accounting.snapshot().spent - self._baseline.spent
            event = proposal.model_copy(
                update={
                    "kind": "result",
                    "timestamp": now,
                    "action_id": result.action_id,
                    "outcome": result.outcome or "DENY",
                    "reason": result.reason,
                    "offline_admissions": count + int(reserved is not None),
                    "approval_id": approval_id,
                }
            )
            sequence, complete = self._record_result(event)
            if result.status == "denied":
                return result if complete else self._denial("AUDIT_UNAVAILABLE")

            with self._state:
                now, stopped = self._time_locked()
                interruption = stopped
                if not complete:
                    interruption = "AUDIT_UNAVAILABLE"
                elif interruption is None and self._expired(now):
                    interruption = "POLICY_EXPIRED"
                elif interruption is None and approval is not None and now >= approval.expires_at:
                    interruption = "APPROVAL_EXPIRED"
                if reserved is not None:
                    # This path is wholly offline, so an interrupted reservation is unsent.
                    settled = self._accounting.resolve(
                        reserved, "confirmed_unsent" if interruption else "confirmed_spent"
                    )
                    assert settled
                count = self._accounting.snapshot().spent - self._baseline.spent
            if sequence is None:
                return self._denial("AUDIT_UNAVAILABLE")
            if interruption:
                correction = event.model_copy(
                    update={
                        "timestamp": now,
                        "outcome": "DENY",
                        "reason": interruption,
                        "offline_admissions": count,
                        "supersedes_sequence": sequence,
                    }
                )
                if not self._record_result(correction)[1]:
                    return self._denial("AUDIT_UNAVAILABLE")
                return self._denial(interruption)
            return result

    def _record_result(self, event: Event) -> tuple[int | None, bool]:
        """Return the result row's sequence and whether it and every alert were recorded."""
        sequence = self._record(event)
        if sequence is None:
            return None, False
        for reason in self._monitor.observe(event):
            alert = self._event("alert", event.timestamp).model_copy(
                update={"reason": reason, "request_id": event.request_id}
            )
            if self._record(alert) is None:
                return sequence, False
        return sequence, True
