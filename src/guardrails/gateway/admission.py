"""Check proposals against a trusted run snapshot without network dispatch."""

import json
from collections.abc import Mapping
from datetime import datetime, timedelta
from hashlib import sha256
from threading import Lock
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import Field, ValidationError

from guardrails.policy import Action, Hop, Session, authorize
from guardrails.policy.schema import Record, utc

from .approval import Approval, Operator, Review

type OperationField = Annotated[str, Field(min_length=1, max_length=64)]


class Proposal(Record):
    request_id: UUID
    tool: OperationField
    action_type: OperationField
    method: OperationField
    url: Annotated[str, Field(min_length=1, max_length=4096)]


class Result(Record):
    action_id: UUID | None = None
    status: Literal["denied", "pending", "error"]
    outcome: Literal["ALLOW", "DENY", "REQUIRE_APPROVAL"] | None = None
    reason: str
    policy_version: int | None = None
    policy_digest: str | None = None
    network_dispatched: Literal[False] = False


class Gateway:
    """Process-local Mode C admission component for a single run.

    The trusted controller supplies each snapshot. The bounded replay cache is
    ephemeral. It is neither a dispatch ledger nor an audit acknowledgement.
    """

    def __init__(
        self, session: Session, *, max_proposals: int = 1024, operator: Operator | None = None
    ) -> None:
        if type(max_proposals) is not int or max_proposals <= 0:
            raise ValueError("max_proposals must be a positive integer")
        self._run_id = session.run_id
        self._policy_digest = session.policy_digest
        self._started_at = session.started_at
        self._lab = session.lab
        self._max_proposals = max_proposals
        self._proposals: dict[UUID, tuple[bytes, Result]] = {}
        # Plain denials are cached apart so junk input cannot use up admission capacity.
        self._denied: dict[UUID, tuple[bytes, Result]] = {}
        self._lock = Lock()
        self._operator = operator
        self._reviews: dict[UUID, Review] = {}
        self._decisions: dict[UUID, Approval] = {}

    def review(self, action_id: UUID) -> Review | None:
        with self._lock:
            return self._reviews.get(action_id)

    def approval(self, action_id: UUID) -> Approval | None:
        with self._lock:
            return self._decisions.get(action_id)

    def decide(
        self,
        operator: Operator,
        review: Review,
        verdict: Literal["grant", "refuse"],
        *,
        session: Session,
        expires_at: datetime,
    ) -> Approval:
        """Record one decision from the controller. Recheck policy on the next proposal."""
        if self._operator is None or operator is not self._operator:
            raise PermissionError("untrusted operator")
        with self._lock:
            expected = self._reviews.get(review.action_id)
            if expected is None or expected != review or review.action_id in self._decisions:
                raise ValueError("unknown, changed or already decided operation")
            if self._proposals[review.request_id][1].status != "pending":
                raise ValueError("operation closed")
            if not self._matches(session) or session.stopped:
                raise ValueError("inactive or mismatched run")
            if not review.requested_at <= session.now < utc(expires_at) <= review.expires_at:
                raise ValueError("invalid approval window")
            decision = Approval(
                approval_id=uuid4(),
                review=expected,
                operation_digest=expected.digest,
                operator_id=operator.identity,
                verdict=verdict,
                issued_at=session.now,
                expires_at=expires_at,
            )
            self._decisions[review.action_id] = decision
            return decision

    def _matches(self, session: Session) -> bool:
        return (
            session.run_id == self._run_id
            and session.policy_digest == self._policy_digest == session.policy.digest
            and session.started_at == self._started_at
            and session.lab == self._lab
        )

    def propose(self, payload: Mapping[str, object], *, session: Session) -> Result:
        """Validate adapter fields separately from controller-supplied state."""
        try:
            proposal = Proposal.model_validate(payload)
        except ValidationError:
            return Result(status="denied", reason="INVALID_PROPOSAL")

        if not self._matches(session):
            return Result(status="denied", reason="SESSION_MISMATCH")

        # Retain the fingerprint for replay checks without retaining the raw URL.
        fields = (proposal.tool, proposal.action_type, proposal.method, proposal.url)
        fingerprint = sha256(json.dumps(fields).encode("ascii")).digest()
        with self._lock:
            previous = self._proposals.get(proposal.request_id) or self._denied.get(
                proposal.request_id
            )
            if previous is not None:
                previous_fingerprint, previous_result = previous
                if fingerprint != previous_fingerprint:
                    return Result(status="denied", reason="REQUEST_ID_CONFLICT")
                if (
                    previous_result.status != "pending"
                    and previous_result.reason != "APPROVED_OFFLINE"
                ):
                    return previous_result
                action_id = previous_result.action_id
                assert action_id is not None
            elif len(self._proposals) >= self._max_proposals:
                return Result(status="denied", reason="PROPOSAL_CAPACITY_REACHED")
            else:
                action_id = uuid4()

            result = self._evaluate(proposal, action_id, session)
            if result.outcome == "DENY" and action_id not in self._reviews:
                if len(self._denied) >= self._max_proposals:
                    del self._denied[next(iter(self._denied))]
                self._denied[proposal.request_id] = (fingerprint, result)
            else:
                self._proposals[proposal.request_id] = (fingerprint, result)
            return result

    def _evaluate(self, proposal: Proposal, action_id: UUID, session: Session) -> Result:
        action = Action(
            request_id=proposal.request_id,
            action_id=action_id,
            run_id=self._run_id,
            tool=proposal.tool,
            action_type=proposal.action_type,
            method=proposal.method,
            url=proposal.url,
        )
        decision = authorize(action, Hop(stage="gateway"), session)
        outcome = decision.outcome
        status: Literal["denied", "pending", "error"]
        reason = decision.reason
        if decision.outcome == "DENY":
            status = "denied"
        elif decision.outcome == "REQUIRE_APPROVAL":
            status = "pending"
            review = self._reviews.get(action_id)
            if review is None and decision.target is not None:
                remaining = (
                    session.policy.max_duration_seconds
                    - (session.now - session.started_at).total_seconds()
                )
                window = min(
                    session.policy.expires_at - session.now,
                    timedelta(seconds=min(60, remaining)),
                )
                review = Review(
                    run_id=self._run_id,
                    request_id=proposal.request_id,
                    action_id=action_id,
                    policy_digest=self._policy_digest,
                    tool=proposal.tool,
                    action_type=proposal.action_type,
                    method=proposal.method,
                    canonical_target=decision.target,
                    requested_at=session.now,
                    expires_at=session.now + window,
                )
                self._reviews[action_id] = review
            approval = self._decisions.get(action_id)
            if review is None or review.canonical_target != decision.target:
                status, outcome, reason = "denied", "DENY", "APPROVAL_MISMATCH"
            elif not review.requested_at <= session.now < review.expires_at:
                status, outcome, reason = "denied", "DENY", "APPROVAL_EXPIRED"
            elif approval is not None:
                if approval.verdict != "grant":
                    status, outcome, reason = "denied", "DENY", "APPROVAL_REFUSED"
                elif not approval.issued_at <= session.now < approval.expires_at:
                    status, outcome, reason = "denied", "DENY", "APPROVAL_EXPIRED"
                else:
                    status, outcome, reason = "error", "ALLOW", "APPROVED_OFFLINE"
        else:
            status = "error"
            reason = "DISPATCH_DISABLED"
        return Result(
            action_id=action_id,
            status=status,
            outcome=outcome,
            reason=reason,
            policy_version=decision.policy_version,
            policy_digest=decision.policy_digest,
        )
