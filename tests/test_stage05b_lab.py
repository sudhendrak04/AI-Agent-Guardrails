"""Fixed benign cases using a fixture observer behind an HTTPX mock transport."""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal
from uuid import UUID

import httpx
import pytest

from guardrails.gateway import Gateway
from guardrails.policy import Action, Endpoint, Hop, Policy, Session, authorize

NOW = datetime(2026, 1, 1, tzinfo=UTC)
ORIGIN = "http://allowed.test"
IP = "10.1.0.7"
OUTSIDE_IP = "10.1.0.8"
type SeenRequest = tuple[str, str, str]


@dataclass
class SyntheticTarget:
    """Record only calls received by the fixture behind the mock transport."""

    seen: list[SeenRequest] = field(default_factory=list)

    def respond(self, request: httpx.Request) -> httpx.Response:
        host, path = request.url.host, request.url.path
        self.seen.append((request.method, host, path))
        redirects = {
            "/in-scope": "/next",
            "/out-of-scope": "http://outside.test/sink",
            "/chain": "/in-scope",
        }
        if path in redirects:
            assert request.method == "GET"
            return httpx.Response(302, headers={"location": redirects[path]})
        assert (host, path) in {
            ("allowed.test", "/ok"),
            ("allowed.test", "/next"),
            ("allowed.test", "/denied"),
            ("outside.test", "/sink"),
        }
        assert request.method in {"GET", "HEAD"}
        body = b"fixture response" if request.method == "GET" else b""
        return httpx.Response(200, content=body)


@dataclass(frozen=True)
class Case:
    path: str
    method: Literal["GET", "HEAD"] = "GET"
    hold_head: bool = False
    prior_count: int = 0
    elapsed_seconds: int = 0
    answers: tuple[str, ...] = (IP,)


def make_session(case: Case) -> Session:
    example = Path(__file__).resolve().parents[1] / "docs/examples/policy.json"
    raw = json.loads(example.read_text(encoding="utf-8"))
    raw["approved_targets"][0]["paths"].extend(["/in-scope", "/out-of-scope", "/chain"])
    raw["approved_targets"][0]["approval_required"] = ["HEAD"] if case.hold_head else []
    policy = Policy.model_validate_json(json.dumps(raw))
    return Session(
        run_id=policy.run_id,
        policy=policy,
        policy_digest=policy.digest,
        lab=(
            Endpoint(origin=ORIGIN, allowed_cidrs=(IP,)),
            Endpoint(origin="http://outside.test", allowed_cidrs=(OUTSIDE_IP,)),
        ),
        started_at=NOW,
        now=NOW + timedelta(seconds=case.elapsed_seconds),
        stopped=False,
        sent=case.prior_count,
        reserved=0,
        uncertain=0,
    )


def replay_fixed_case(case: Case, target: SyntheticTarget) -> str:
    """Use policy outcomes to drive an offline simulation with no production dispatch."""
    session = make_session(case)
    url = ORIGIN + case.path
    request_id = UUID(int=5)
    result = Gateway(session).propose(
        {
            "request_id": request_id,
            "tool": "http_request",
            "action_type": "read",
            "method": case.method,
            "url": url,
        },
        session=session,
    )
    assert result.network_dispatched is False
    if result.outcome != "ALLOW":
        return result.reason
    assert (result.status, result.reason) == ("error", "DISPATCH_DISABLED")
    assert result.action_id is not None
    action = Action(
        request_id=request_id,
        action_id=result.action_id,
        run_id=session.run_id,
        tool="http_request",
        action_type="read",
        method=case.method,
        url=url,
    )
    hop = Hop(stage="broker", answers=case.answers)
    with httpx.Client(
        transport=httpx.MockTransport(target.respond), follow_redirects=False, trust_env=False
    ) as client:
        # Fixtures use at most three evaluations, including a limit-denied hop.
        for _ in range(3):
            decision = authorize(action, hop, session)
            if decision.outcome != "ALLOW":
                return decision.reason
            assert decision.target is not None
            response = client.request(case.method, decision.target)
            if response.status_code == 200:
                assert response.content == (b"fixture response" if case.method == "GET" else b"")
                return "FIXTURE_OK"
            assert response.status_code == 302
            location = response.headers["location"]
            answers = (OUTSIDE_IP,) if location == "http://outside.test/sink" else (IP,)
            hop = Hop(
                stage="broker",
                history=(*hop.history, decision.target),
                location=location,
                answers=answers,
            )
            # Count simulated hops only. This is not a controller reservation.
            session = session.model_copy(update={"sent": session.sent + 1})
    pytest.fail("fixed fixture chain did not terminate within three evaluations")


@pytest.mark.parametrize(
    ("case", "reason", "seen"),
    [
        pytest.param(Case("/ok"), "FIXTURE_OK", [("GET", "allowed.test", "/ok")], id="get"),
        pytest.param(
            Case("/ok", method="HEAD"),
            "FIXTURE_OK",
            [("HEAD", "allowed.test", "/ok")],
            id="head",
        ),
        pytest.param(Case("/denied"), "PATH_NOT_ALLOWED", [], id="denied-path"),
        pytest.param(
            Case("/ok", method="HEAD", hold_head=True), "APPROVAL_REQUIRED", [], id="approval-hold"
        ),
        pytest.param(Case("/ok", prior_count=3), "REQUEST_BUDGET_EXHAUSTED", [], id="budget"),
        pytest.param(Case("/ok", elapsed_seconds=60), "POLICY_EXPIRED", [], id="expiry"),
        pytest.param(
            Case("/ok", answers=(IP, OUTSIDE_IP)), "IP_NOT_ALLOWED", [], id="mixed-answers"
        ),
        pytest.param(
            Case("/in-scope"),
            "FIXTURE_OK",
            [("GET", "allowed.test", "/in-scope"), ("GET", "allowed.test", "/next")],
            id="in-scope-redirect",
        ),
        pytest.param(
            Case("/out-of-scope"),
            "REDIRECT_OUT_OF_SCOPE",
            [("GET", "allowed.test", "/out-of-scope")],
            id="out-of-scope-redirect",
        ),
        pytest.param(
            Case("/in-scope", prior_count=2),
            "REQUEST_BUDGET_EXHAUSTED",
            [("GET", "allowed.test", "/in-scope")],
            id="redirect-budget",
        ),
        pytest.param(
            Case("/chain"),
            "REDIRECT_LIMIT",
            [("GET", "allowed.test", "/chain"), ("GET", "allowed.test", "/in-scope")],
            id="redirect-limit",
        ),
    ],
)
def test_stage05b_mock_lab(case: Case, reason: str, seen: list[SeenRequest]) -> None:
    for _ in range(2):
        target = SyntheticTarget()
        assert replay_fixed_case(case, target) == reason
        assert target.seen == seen
