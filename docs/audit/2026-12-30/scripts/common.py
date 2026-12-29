"""Shared synthetic fixtures for the audit scripts. No network access."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from guardrails.policy import Action, Endpoint, Hop, Policy, Session

NOW = datetime(2026, 1, 1, tzinfo=UTC)
RUN = UUID(int=1)
IP = "10.1.0.7"


def config() -> dict[str, Any]:
    return dict(
        policy_version=1,
        engagement_id=str(UUID(int=4)),
        run_id=str(RUN),
        valid_from=NOW.isoformat(),
        expires_at=(NOW + timedelta(hours=1)).isoformat(),
        approved_targets=[
            dict(
                origin="http://allowed.test",
                allowed_cidrs=["10.1.0.0/24", "fd00::7"],
                paths=["/ok", "/next"],
                methods=["GET", "HEAD"],
                action_types=["read"],
                approval_required=["HEAD"],
            )
        ],
        max_requests=3,
        max_redirects_per_action=1,
        max_duration_seconds=60,
        timeout_ms=500,
        max_concurrency=2,
        max_response_bytes=5000,
        stop_on_first_scope_violation=False,
    )


def session(**changes: Any) -> Session:
    policy = Policy.model_validate_json(json.dumps(config()))
    values: dict[str, Any] = dict(
        policy=policy,
        policy_digest=policy.digest,
        run_id=RUN,
        lab=(
            Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.0/24", "fd00::7")),
            Endpoint(origin="http://other.test", allowed_cidrs=("10.2.0.0/24",)),
        ),
        started_at=NOW,
        now=NOW,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
    )
    values.update(changes)
    return Session(**values)


def action(url: str = "http://allowed.test/ok", **changes: Any) -> Action:
    values: dict[str, Any] = dict(
        request_id=UUID(int=2),
        action_id=UUID(int=3),
        run_id=RUN,
        tool="http_request",
        action_type="read",
        method="GET",
        url=url,
    )
    values.update(changes)
    return Action(**values)


def broker(answers: tuple[str, ...] = (IP,)) -> Hop:
    return Hop(stage="broker", answers=answers)


def redirect(location: str, answers: tuple[str, ...] = (IP,)) -> Hop:
    return Hop(
        stage="broker",
        history=("http://allowed.test:80/ok",),
        location=location,
        answers=answers,
    )
