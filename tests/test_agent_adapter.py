"""Exercise the Stage 06 entry points with the gateway and fixed fixtures."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest

from guardrails.agent_adapter import DeterministicMock, Observation, run_workflow
from guardrails.agent_adapter.demo import main, run_demo
from guardrails.gateway import Gateway, Proposal
from guardrails.policy import Endpoint, Session, load_policy


@pytest.fixture
def session() -> Session:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    path = Path(__file__).resolve().parents[1] / "docs/examples/policy.json"
    policy = load_policy(path, now=now)
    return Session(
        policy=policy,
        policy_digest=policy.digest,
        run_id=policy.run_id,
        lab=(Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.7",)),),
        started_at=now,
        now=now,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
    )


@dataclass
class AlternateAdapter:
    proposal: Proposal

    def propose(self, observations: tuple[Observation, ...]) -> Proposal:
        return self.proposal


def test_demos_share_gateway_and_use_no_network() -> None:
    real_propose = Gateway.propose
    with (
        patch.object(Gateway, "propose", autospec=True, side_effect=real_propose) as propose,
        patch("socket.socket") as socket,
        patch("socket.getaddrinfo") as resolve,
    ):
        authorized = run_demo("authorized")
        denied = run_demo("denied")

    assert propose.call_count == 4
    socket.assert_not_called()
    resolve.assert_not_called()
    assert authorized.status == "completed"
    assert [step.target for step in authorized.steps] == [
        "http://allowed.test/ok",
        "http://allowed.test/next",
    ]
    for step in (*authorized.steps, denied.steps[0]):
        assert step.gateway.outcome == "ALLOW"
        assert step.gateway.reason == "DISPATCH_DISABLED"
        assert step.observation is not None
        assert step.observation.source == "synthetic_fixture"
    assert denied.status == "blocked"
    assert denied.reason == "ORIGIN_NOT_ALLOWED"
    assert denied.steps[-1].gateway.outcome == "DENY"
    assert denied.steps[-1].observation is None
    assert all(not step.gateway.network_dispatched for step in (*authorized.steps, *denied.steps))


def test_replay_is_deterministic_except_gateway_action_ids() -> None:
    fields = {"steps": {"__all__": {"gateway": {"action_id"}}}}
    assert run_demo("denied").model_dump(exclude=fields) == run_demo("denied").model_dump(
        exclude=fields
    )


def test_alternate_adapter_cannot_turn_approval_hold_into_observation(session: Session) -> None:
    adapter = AlternateAdapter(
        Proposal(
            request_id=UUID(int=9),
            tool="http_request",
            action_type="read",
            method="HEAD",
            url="http://allowed.test/ok",
        )
    )
    trace = run_workflow(adapter, session)
    assert trace.status == "blocked"
    assert trace.steps[0].gateway.outcome == "REQUIRE_APPROVAL"
    assert trace.steps[0].observation is None


def test_invalid_target_is_omitted_from_trace(session: Session) -> None:
    trace = run_workflow(DeterministicMock(("http://secret@allowed.test/ok",)), session)
    assert trace.reason == "INVALID_URL"
    assert trace.steps[0].target is None
    assert "secret" not in trace.model_dump_json()


def test_proposal_limit_stops_an_adapter(session: Session) -> None:
    trace = run_workflow(
        DeterministicMock(("http://allowed.test/ok", "http://allowed.test/next")),
        session,
        max_proposals=1,
    )
    assert trace.status == "proposal_limit"
    assert len(trace.steps) == 1


def test_retry_does_not_replay_a_fixture_observation(session: Session) -> None:
    trace = run_workflow(
        AlternateAdapter(
            Proposal(
                request_id=UUID(int=9),
                tool="http_request",
                action_type="read",
                method="GET",
                url="http://allowed.test/ok",
            )
        ),
        session,
    )
    first, second = trace.steps
    assert first.gateway == second.gateway
    assert first.observation is not None
    assert second.observation is None
    assert trace.reason == "REPLAY_NO_OBSERVATION"


def test_external_adapter_selection_fails_closed() -> None:
    with (
        patch("sys.argv", ["demo", "authorized", "--adapter", "external-llm"]),
        patch("guardrails.agent_adapter.demo.run_demo") as demo,
        pytest.raises(SystemExit) as error,
    ):
        main()
    assert error.value.code == 2
    demo.assert_not_called()
