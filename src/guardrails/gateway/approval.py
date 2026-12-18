"""Operator-only records for the offline, initial-hop approval checkpoint."""

from datetime import datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID

from pydantic import Field

from guardrails.policy.schema import Record


class Operator(Record):
    """The controller retains this instance as an in-process capability."""

    identity: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,64}$")


class Review(Record):
    run_id: UUID
    action_id: UUID
    request_id: UUID
    policy_digest: str
    tool: str
    action_type: str
    method: str
    canonical_target: str
    hop: Literal[0] = 0
    requested_at: datetime
    expires_at: datetime

    @property
    def digest(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()


class Approval(Record):
    approval_id: UUID
    review: Review
    operation_digest: str
    operator_id: str
    verdict: Literal["grant", "refuse"]
    issued_at: datetime
    expires_at: datetime
    consumed: Literal[False] = False
