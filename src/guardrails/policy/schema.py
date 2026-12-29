"""Operator-owned policy and lab records. Invalid input prevents startup."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, field_validator, model_validator

from .urls import canonical, path_only

type Method = Literal["GET", "HEAD"]
type Strings = Annotated[tuple[str, ...], Field(min_length=1)]
LAB_BLOCKS = tuple(
    ip_network(c)
    for c in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "fc00::/7", "::1/128")
)


class Record(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", hide_input_in_errors=True)


class Endpoint(Record):
    origin: str
    allowed_cidrs: Strings

    @field_validator("origin")
    @classmethod
    def origin_only(cls, value: str) -> str:
        normalized = canonical(value)
        if not normalized.endswith("/") or "/" in normalized[7:-1]:
            raise ValueError("origin must omit path")
        return normalized[:-1]

    @field_validator("allowed_cidrs")
    @classmethod
    def lab_ranges(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        for value in values:
            network = ip_network(value)
            if "%" in value or not any(
                network.version == b.version
                and network.network_address in b
                and network.broadcast_address in b
                for b in LAB_BLOCKS
            ):
                raise ValueError("outside lab address space")
        return values

    @model_validator(mode="after")
    def check_literal(self) -> Self:
        try:
            literal = ip_address(urlsplit(self.origin).hostname or "")
        except ValueError:
            return self
        if not any(literal in ip_network(c) for c in self.allowed_cidrs):
            raise ValueError("literal outside permitted addresses")
        return self


class Target(Endpoint):
    paths: Strings
    methods: Annotated[tuple[Method, ...], Field(min_length=1)]
    action_types: Annotated[tuple[Literal["read"], ...], Field(min_length=1)]
    approval_required: tuple[Method, ...]

    @model_validator(mode="after")
    def operations(self) -> Self:
        for path in self.paths:
            path_only(path)
        if not set(self.approval_required) <= set(self.methods):
            raise ValueError("unknown approval operation")
        return self


def utc(value: datetime) -> datetime:
    if value.utcoffset() != timedelta(0):
        raise ValueError("UTC required")
    return value


class Policy(Record):
    policy_version: PositiveInt
    engagement_id: UUID
    run_id: UUID
    valid_from: datetime
    expires_at: datetime
    approved_targets: Annotated[tuple[Target, ...], Field(min_length=1)]
    max_requests: PositiveInt
    max_redirects_per_action: Annotated[int, Field(ge=0)]
    max_duration_seconds: PositiveInt
    timeout_ms: PositiveInt
    max_concurrency: PositiveInt
    max_response_bytes: PositiveInt
    stop_on_first_scope_violation: bool

    @model_validator(mode="after")
    def validate_scope(self) -> Self:
        if utc(self.valid_from) >= utc(self.expires_at):
            raise ValueError("empty validity window")
        if len({t.origin for t in self.approved_targets}) != len(self.approved_targets):
            raise ValueError("ambiguous target")
        return self

    @property
    def digest(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate policy field")
    return result


def load_policy(path: Path, *, now: datetime | None = None) -> Policy:
    raw = path.read_text(encoding="utf-8")
    try:
        json.loads(raw, object_pairs_hook=unique)
    except RecursionError:
        raise ValueError("policy nesting too deep") from None
    policy = Policy.model_validate_json(raw)
    if not policy.valid_from <= utc(now or datetime.now(UTC)) < policy.expires_at:
        raise ValueError("inactive policy")
    return policy
