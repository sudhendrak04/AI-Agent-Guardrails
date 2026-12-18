"""Exercise admission with the real evaluator and synthetic policy inputs."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest

from guardrails.gateway import Gateway
from guardrails.policy import Endpoint, Session, load_policy

NOW = datetime(2026, 1, 1, tzinfo=UTC)
URL = "http://allowed.test/ok"


@pytest.fixture
def session() -> Session:
    example = Path(__file__).resolve().parents[1] / "docs/examples/policy.json"
    policy = load_policy(example, now=NOW)
    return Session(
        policy=policy,
        policy_digest=policy.digest,
        run_id=policy.run_id,
        lab=(Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.7",)),),
        started_at=NOW,
        now=NOW,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
    )


def payload(**overrides: object) -> dict[str, object]:
    return (
        dict[str, object](
            request_id=UUID(int=5), tool="http_request", action_type="read", method="GET", url=URL
        )
        | overrides
    )


@pytest.mark.parametrize(
    ("fields", "status", "outcome", "reason"),
    [
        ({}, "error", "ALLOW", "DISPATCH_DISABLED"),
        ({"method": "HEAD"}, "pending", "REQUIRE_APPROVAL", "APPROVAL_REQUIRED"),
        ({"method": "POST"}, "denied", "DENY", "METHOD_NOT_ALLOWED"),
        ({"tool": "shell"}, "denied", "DENY", "TOOL_NOT_ALLOWED"),
        ({"url": "https://allowed.test/ok"}, "denied", "DENY", "INVALID_URL"),
        ({"url": "http://allowed.test/other"}, "denied", "DENY", "PATH_NOT_ALLOWED"),
        ({"url": "http://outside.test/ok"}, "denied", "DENY", "LAB_ORIGIN_DENIED"),
    ],
)
def test_admission_never_invokes_network_or_subprocess(
    session: Session, fields: dict[str, object], status: str, outcome: str, reason: str
) -> None:
    with (
        patch("socket.socket") as socket,
        patch("socket.getaddrinfo") as resolve,
        patch("subprocess.Popen") as spawn,
    ):
        result = Gateway(session).propose(payload(**fields), session=session)

    assert (result.status, result.outcome, result.reason) == (status, outcome, reason)
    assert result.action_id is not None
    assert result.policy_digest == session.policy_digest
    assert not result.network_dispatched
    socket.assert_not_called()
    resolve.assert_not_called()
    spawn.assert_not_called()


@pytest.mark.parametrize(
    "field", ["headers", "body", "target_ip", "mode", "run_id", "approval", "proxy"]
)
def test_adapter_cannot_supply_trusted_fields(session: Session, field: str) -> None:
    result = Gateway(session).propose(payload(**{field: "test-value"}), session=session)
    assert result.status == "denied"
    assert result.reason == "INVALID_PROPOSAL"
    assert "test-value" not in result.model_dump_json()


@pytest.mark.parametrize("changes", [{"url": "x" * 4097}, {"request_id": "invalid"}])
def test_invalid_proposal(session: Session, changes: dict[str, object]) -> None:
    result = Gateway(session).propose(payload(**changes), session=session)
    assert result.reason == "INVALID_PROPOSAL"
    assert result.action_id is None


def test_metadata_omits_raw_url(session: Session) -> None:
    result = Gateway(session).propose(
        payload(url="http://example-secret@allowed.test/ok"), session=session
    )
    assert result.reason == "INVALID_URL"
    assert "example-secret" not in result.model_dump_json()
    assert "allowed.test" not in result.model_dump_json()


def test_replay_and_bounded_cache(session: Session) -> None:
    gateway = Gateway(session, max_proposals=1)
    first = gateway.propose(payload(), session=session)
    assert gateway.propose(payload(), session=session) == first
    assert gateway.propose(payload(method="HEAD"), session=session).reason == "REQUEST_ID_CONFLICT"
    assert (
        gateway.propose(payload(request_id=UUID(int=6)), session=session).reason
        == "PROPOSAL_CAPACITY_REACHED"
    )


def test_concurrent_duplicates_get_one_action_id(session: Session) -> None:
    gateway = Gateway(session)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(gateway.propose, payload(), session=session) for _ in range(12)]
    results = [job.result() for job in jobs]
    assert all(result == results[0] for result in results)
    assert results[0].action_id is not None


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"stopped": True}, "STOPPED"),
        ({"sent": 1, "reserved": 1, "uncertain": 1}, "REQUEST_BUDGET_EXHAUSTED"),
        ({"now": NOW + timedelta(seconds=60)}, "POLICY_EXPIRED"),
    ],
)
def test_pending_hold_rechecks_trusted_state(
    session: Session, changes: dict[str, object], reason: str
) -> None:
    gateway = Gateway(session)
    request = payload(method="HEAD")
    pending = gateway.propose(request, session=session)
    denied = gateway.propose(request, session=session.model_copy(update=changes))
    assert pending.status == "pending"
    assert denied.status == "denied"
    assert denied.reason == reason
    assert denied.action_id == pending.action_id


@pytest.mark.parametrize(
    "changes", [{"run_id": UUID(int=6)}, {"policy_digest": "changed"}, {"lab": ()}]
)
def test_run_context_is_bound(session: Session, changes: dict[str, object]) -> None:
    result = Gateway(session).propose(payload(), session=session.model_copy(update=changes))
    assert result.reason == "SESSION_MISMATCH"
