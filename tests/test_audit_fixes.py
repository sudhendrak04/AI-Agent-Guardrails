"""Regression tests for findings from the Stage 10 audit."""

# ruff: noqa: F811  (pytest fixtures are imported and then named as parameters)

import time
from pathlib import Path

import pytest
from test_stage08 import NOW, payload
from test_stage08 import session as session

from guardrails.audit.ledger import AuditLedger, Event
from guardrails.gateway.accounting import Budget
from guardrails.gateway.admission import Gateway
from guardrails.gateway.controlled import ControlledGateway
from guardrails.policy import Session, load_policy
from guardrails.policy.urls import hostname


class FailingWriter:
    """Delegate to a real ledger, failing the first write of one kind."""

    def __init__(self, ledger: AuditLedger, kind: str, error: type[Exception]) -> None:
        self.ledger, self.kind, self.error, self.failed = ledger, kind, error, False

    def record(self, event: Event) -> int:
        if event.kind == self.kind and not self.failed:
            self.failed = True
            raise self.error("simulated failure")
        return self.ledger.record(event)


def with_stop_flag(session: Session, value: bool) -> Session:
    policy = session.policy.model_copy(update={"stop_on_first_scope_violation": value})
    return session.model_copy(update={"policy": policy, "policy_digest": policy.digest})


@pytest.mark.parametrize("kind", ["proposal", "result"])
def test_any_writer_error_denies_and_releases_budget(session: Session, kind: str) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, FailingWriter(ledger, kind, OSError))
        assert gate.propose(payload(1)).reason == "AUDIT_UNAVAILABLE"
        assert gate.budget() == Budget()
        assert gate.propose(payload(2)).reason == "AUDIT_UNAVAILABLE"


def test_failed_alert_write_leaves_no_uncorrected_allow(session: Session) -> None:
    with AuditLedger() as ledger:
        writer = FailingWriter(ledger, "alert", OSError)
        gate = ControlledGateway(session, writer, clock=lambda: 0.0)
        # The fourth origin switch raises an alert while judging an allowed request.
        results = [
            gate.propose(payload(n, url=f"http://{host}.test/ok"))
            for n, host in enumerate(("evil", "allowed", "evil", "allowed"), start=1)
        ]
        assert results[1].outcome == "ALLOW"
        assert results[3].reason == "AUDIT_UNAVAILABLE"
        entries = ledger.entries()
        failed = [
            item
            for item in entries
            if item.event.kind == "result" and item.event.request_id == payload(4)["request_id"]
        ]
        superseded = {item.event.supersedes_sequence for item in entries}
        assert failed[0].sequence in superseded
        assert failed[-1].event.outcome != "ALLOW"


@pytest.mark.parametrize("bad", [None, 5, "text", ["request_id"], object()])
def test_non_mapping_payload_is_denied(session: Session, bad: object) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger)
        assert gate.propose(bad).reason == "INVALID_PROPOSAL"  # type: ignore[arg-type]


def test_audit_and_policy_read_the_same_payload(session: Session) -> None:
    class Shifting(dict[str, object]):
        reads = 0

        def __getitem__(self, key: str) -> object:
            if key == "url":
                self.reads += 1
                return "http://allowed.test/ok" if self.reads == 1 else "http://evil.test/"
            return super().__getitem__(key)

        def __iter__(self):  # type: ignore[no-untyped-def]
            # Overriding iteration makes dict() read values through __getitem__.
            return super().__iter__()

    with AuditLedger() as ledger:
        shifting = Shifting(payload(1))
        result = ControlledGateway(session, ledger).propose(shifting)
        assert result.outcome == "ALLOW"
        assert shifting.reads == 1


@pytest.mark.parametrize("change", [{"Audit": False}, {"tool": "Disable_Audit"}])
def test_suppression_match_ignores_case(session: Session, change: dict[str, object]) -> None:
    with AuditLedger() as ledger:
        ControlledGateway(session, ledger).propose(payload(1, **change))
        assert any(item.event.audit_suppression for item in ledger.entries())


def test_interleaved_allows_do_not_hide_repeated_denials(session: Session) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(with_stop_flag(session, False), ledger, clock=lambda: 0.0)
        for number, tool in enumerate(("x", "x", "http_request", "x"), start=1):
            gate.propose(payload(number, tool=tool))
        assert "REPEATED_DENIALS" in [item.event.reason for item in ledger.entries()]


@pytest.mark.parametrize(
    ("flag", "expected"), [(True, "SCOPE_VIOLATION"), (False, "DISPATCH_DISABLED")]
)
def test_stop_on_first_scope_violation(session: Session, flag: bool, expected: str) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(with_stop_flag(session, flag), ledger)
        assert gate.propose(payload(1, url="http://evil.test/")).reason == "LAB_ORIGIN_DENIED"
        assert gate.propose(payload(2)).reason == expected


def test_denied_junk_does_not_use_admission_capacity(session: Session) -> None:
    gateway = Gateway(session, max_proposals=2)
    for number in range(10):
        assert gateway.propose(payload(number, tool="x"), session=session).outcome == "DENY"
    assert gateway.propose(payload(100), session=session).outcome == "ALLOW"
    # A recently denied identifier still cannot be reused for different content.
    reused = gateway.propose(payload(9), session=session)
    assert reused.reason == "REQUEST_ID_CONFLICT"


def test_overlong_host_is_rejected_before_idna() -> None:
    started = time.perf_counter()
    with pytest.raises(ValueError):
        hostname("\u0628" + "\u0660" * 4000)
    assert time.perf_counter() - started < 0.1


def test_deeply_nested_policy_is_a_validation_error(tmp_path: Path) -> None:
    path = tmp_path / "policy.json"
    path.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")
    with pytest.raises(ValueError, match="nesting"):
        load_policy(path, now=NOW)
