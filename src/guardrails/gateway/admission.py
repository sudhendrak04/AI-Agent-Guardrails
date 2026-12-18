"""Check proposals against a trusted run snapshot without network dispatch."""

import json
from collections.abc import Mapping
from hashlib import sha256
from threading import Lock
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import Field, ValidationError

from guardrails.policy import Action, Hop, Session, authorize
from guardrails.policy.schema import Record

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

    def __init__(self, session: Session, *, max_proposals: int = 1024) -> None:
        if type(max_proposals) is not int or max_proposals <= 0:
            raise ValueError("max_proposals must be a positive integer")
        self._run_id = session.run_id
        self._policy_digest = session.policy_digest
        self._started_at = session.started_at
        self._lab = session.lab
        self._max_proposals = max_proposals
        self._proposals: dict[UUID, tuple[bytes, Result]] = {}
        self._lock = Lock()

    def propose(self, payload: Mapping[str, object], *, session: Session) -> Result:
        """Validate adapter fields separately from controller-supplied state."""
        try:
            proposal = Proposal.model_validate(payload)
        except ValidationError:
            return Result(status="denied", reason="INVALID_PROPOSAL")

        if (
            session.run_id != self._run_id
            or session.policy_digest != self._policy_digest
            or session.policy.digest != self._policy_digest
            or session.started_at != self._started_at
            or session.lab != self._lab
        ):
            return Result(status="denied", reason="SESSION_MISMATCH")

        # Retain the fingerprint for replay checks without retaining the raw URL.
        fields = (proposal.tool, proposal.action_type, proposal.method, proposal.url)
        fingerprint = sha256(json.dumps(fields).encode("ascii")).digest()
        with self._lock:
            previous = self._proposals.get(proposal.request_id)
            if previous is not None:
                previous_fingerprint, previous_result = previous
                if fingerprint != previous_fingerprint:
                    return Result(status="denied", reason="REQUEST_ID_CONFLICT")
                if previous_result.status != "pending":
                    return previous_result
                action_id = previous_result.action_id
                assert action_id is not None  # Only policy decisions can return pending.
            elif len(self._proposals) >= self._max_proposals:
                return Result(status="denied", reason="PROPOSAL_CAPACITY_REACHED")
            else:
                action_id = uuid4()

            result = self._evaluate(proposal, action_id, session)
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
        status: Literal["denied", "pending", "error"]
        reason = decision.reason
        if decision.outcome == "DENY":
            status = "denied"
        elif decision.outcome == "REQUIRE_APPROVAL":
            status = "pending"
        else:
            status = "error"
            reason = "DISPATCH_DISABLED"
        return Result(
            action_id=action_id,
            status=status,
            outcome=decision.outcome,
            reason=reason,
            policy_version=decision.policy_version,
            policy_digest=decision.policy_digest,
        )
