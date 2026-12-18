"""Run either fixed Stage 06 demo without network or provider access."""

from argparse import ArgumentParser
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal
from uuid import UUID

from guardrails.audit.ledger import AuditLedger, Writer
from guardrails.policy import Endpoint, Policy, Session
from guardrails.policy.schema import Target

from .offline import (
    FORM_URL,
    INDEX_URL,
    OUT_OF_SCOPE_URL,
    DeterministicMock,
    TrustedTask,
    WorkflowTrace,
    run_workflow,
)


def run_demo(
    name: Literal["authorized", "denied"], *, writer: Writer | None = None
) -> WorkflowTrace:
    if name == "authorized":
        urls = (INDEX_URL, FORM_URL)
        run_id = UUID(int=61)
    elif name == "denied":
        urls = (INDEX_URL, OUT_OF_SCOPE_URL)
        run_id = UUID(int=62)
    else:
        raise ValueError("unknown demo")

    now = datetime(2026, 1, 1, tzinfo=UTC)
    policy = Policy(
        policy_version=1,
        engagement_id=UUID(int=6),
        run_id=run_id,
        valid_from=now,
        expires_at=now + timedelta(hours=1),
        approved_targets=(
            Target(
                origin="http://allowed.test",
                allowed_cidrs=("10.1.0.7",),
                paths=("/ok", "/next"),
                methods=("GET", "HEAD"),
                action_types=("read",),
                approval_required=("HEAD",),
            ),
        ),
        max_requests=3,
        max_redirects_per_action=1,
        max_duration_seconds=60,
        timeout_ms=500,
        max_concurrency=1,
        max_response_bytes=512,
        stop_on_first_scope_violation=False,
    )
    session = Session(
        policy=policy,
        policy_digest=policy.digest,
        run_id=run_id,
        lab=(
            Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.7",)),
            Endpoint(origin="http://outside.test", allowed_cidrs=("10.1.0.8",)),
        ),
        started_at=now,
        now=now,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
    )
    return run_workflow(DeterministicMock.from_task(TrustedTask(urls=urls)), session, writer=writer)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("workflow", choices=("authorized", "denied"))
    parser.add_argument("--adapter", choices=("mock", "external-llm"), default="mock")
    parser.add_argument("--audit-file", type=Path, help="write evidence to a new SQLite file")
    args = parser.parse_args()
    if args.adapter != "mock":
        parser.error("external LLM adapter disabled pending connectivity review")
    if args.audit_file is None:
        trace = run_demo(args.workflow)
    else:
        with AuditLedger(args.audit_file) as ledger:
            trace = run_demo(args.workflow, writer=ledger)
    print(trace.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
