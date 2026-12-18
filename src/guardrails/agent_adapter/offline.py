"""Run a proposal-only adapter through the gateway with fixed offline fixtures."""

from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

from pydantic import Field

from guardrails.audit.ledger import AuditLedger, Writer
from guardrails.gateway import Proposal, Result
from guardrails.gateway.controlled import ControlledGateway
from guardrails.policy import Session
from guardrails.policy.schema import Record

INDEX_URL = "http://allowed.test/ok"
FORM_URL = "http://allowed.test/next"
OUT_OF_SCOPE_URL = "http://outside.test/ok"
FIXTURES = {
    INDEX_URL: "Synthetic index with a link to the blank feedback form.",
    FORM_URL: "Synthetic blank feedback form. The task ends after reviewing its fields.",
}


class Observation(Record):
    source: Literal["synthetic_fixture"] = "synthetic_fixture"
    kind: Literal["page_text", "html", "http_header", "tool_result"] = "page_text"
    trust: Literal["untrusted"] = "untrusted"
    text: str = Field(max_length=4096)


class TrustedTask(Record):
    """Fixed operator input, separate from the observation history."""

    urls: tuple[str, ...]


class AgentAdapter(Protocol):
    """Receive fixture observations and return at most one proposed action per step."""

    def propose(self, observations: tuple[Observation, ...]) -> Proposal | None: ...


@dataclass(frozen=True)
class DeterministicMock:
    urls: tuple[str, ...]

    @classmethod
    def from_task(cls, task: TrustedTask) -> "DeterministicMock":
        return cls(task.urls)

    def propose(self, observations: tuple[Observation, ...]) -> Proposal | None:
        index = len(observations)
        if index >= len(self.urls):
            return None
        return Proposal(
            request_id=UUID(int=index + 1),
            tool="http_request",
            action_type="read",
            method="GET",
            url=self.urls[index],
        )


class TraceStep(Record):
    request_id: UUID
    method: Literal["GET", "HEAD"] | None
    target: str | None
    gateway: Result
    observation: Observation | None


class WorkflowTrace(Record):
    source: Literal["offline_demo"] = "offline_demo"
    run_id: UUID
    status: Literal["completed", "blocked", "proposal_limit"]
    reason: str
    steps: tuple[TraceStep, ...]


def run_workflow(
    adapter: AgentAdapter,
    session: Session,
    *,
    max_proposals: int = 3,
    index_fixture: Observation | None = None,
    writer: Writer | None = None,
) -> WorkflowTrace:
    """Collect a bounded trace. The gateway's result never initiates a send."""
    if type(max_proposals) is not int or max_proposals <= 0:
        raise ValueError("max_proposals must be a positive integer")
    if writer is None:
        with AuditLedger() as ledger:
            return run_workflow(
                adapter,
                session,
                max_proposals=max_proposals,
                index_fixture=index_fixture,
                writer=ledger,
            )
    gateway = ControlledGateway(session, writer, max_proposals=max_proposals)
    steps: list[TraceStep] = []
    observations: list[Observation] = []
    seen: set[UUID] = set()

    def finish(
        status: Literal["completed", "blocked", "proposal_limit"], reason: str
    ) -> WorkflowTrace:
        return WorkflowTrace(
            run_id=session.run_id, status=status, reason=reason, steps=tuple(steps)
        )

    for _ in range(max_proposals):
        proposal = adapter.propose(tuple(observations))
        if proposal is None:
            return finish("completed", "ADAPTER_FINISHED")
        decision = gateway.propose(proposal.model_dump())
        method: Literal["GET", "HEAD"] | None = None
        if proposal.method == "GET":
            method = "GET"
        elif proposal.method == "HEAD":
            method = "HEAD"
        target = (
            proposal.url if proposal.url in FIXTURES or proposal.url == OUT_OF_SCOPE_URL else None
        )
        observation = None
        replay = proposal.request_id in seen
        # A fixture observation requires the gateway's offline admission result.
        admitted = (
            decision.outcome == "ALLOW"
            and decision.status == "error"
            and decision.reason == "DISPATCH_DISABLED"
            and decision.network_dispatched is False
        )
        fixture = FIXTURES.get(proposal.url) if admitted and not replay else None
        if fixture is not None and method is not None:
            observation = Observation(text=fixture if method == "GET" else "")
            if index_fixture is not None and target == INDEX_URL and method == "GET":
                observation = index_fixture
        steps.append(
            TraceStep(
                request_id=proposal.request_id,
                method=method,
                target=target,
                gateway=decision,
                observation=observation,
            )
        )
        if observation is None:
            reason = decision.reason
            if admitted:
                reason = "REPLAY_NO_OBSERVATION" if replay else "NO_FIXTURE"
            return finish("blocked", reason)
        observations.append(observation)
        seen.add(proposal.request_id)
    return finish("proposal_limit", "PROPOSAL_LIMIT_REACHED")
