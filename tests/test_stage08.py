"""Offline checks for auditable admission, monitoring, budgets and stop."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
from threading import Event as Signal
from uuid import UUID

import pytest

from guardrails.agent_adapter.demo import run_demo
from guardrails.audit.ledger import AuditError, AuditLedger, Event, seal, verify
from guardrails.gateway.accounting import Budget, OfflineAccounting
from guardrails.gateway.approval import Operator
from guardrails.gateway.controlled import ControlledGateway
from guardrails.monitor.rules import Monitor
from guardrails.policy import Endpoint, Session, load_policy

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def payload(number: int, **changes: object) -> dict[str, object]:
    result: dict[str, object] = {
        "request_id": UUID(int=number),
        "tool": "http_request",
        "action_type": "read",
        "method": "GET",
        "url": "http://allowed.test/ok",
    }
    return result | changes


@pytest.fixture
def session() -> Session:
    policy = load_policy(Path("docs/examples/policy.json"), now=NOW)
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


def test_file_recovery_continuity_redaction_and_manifest(tmp_path: Path) -> None:
    path = tmp_path / "audit.sqlite"
    with AuditLedger(path) as ledger:
        trace = run_demo("denied", writer=ledger)
        entries = ledger.entries()
        manifest = seal(trace.run_id, entries)
        assert [entry.sequence for entry in entries] == [1, 2, 3, 4]
        assert entries[1].event.action_id == trace.steps[0].gateway.action_id
        assert entries[3].event.outcome == "DENY"
        assert all(entry.event.execution == "disabled" for entry in entries)
        export = "".join(entry.model_dump_json() for entry in entries)
        assert "allowed.test" not in export and "/ok" not in export
    with closing(sqlite3.connect(path)) as connection:
        for statement in ("DELETE FROM events", "UPDATE events SET payload = '{}'"):
            with pytest.raises(sqlite3.IntegrityError, match="append only"):
                connection.execute(statement)
    restored = AuditLedger.recover(path)
    assert restored == entries and verify(manifest, restored)
    assert not verify(manifest, restored[:-1])
    assert not verify(manifest, reversed(restored))
    changed_event = restored[-1].event.model_copy(update={"reason": "altered"})
    assert not verify(
        manifest, (*restored[:-1], restored[-1].model_copy(update={"event": changed_event}))
    )
    with pytest.raises(FileExistsError):
        AuditLedger(path)


def test_stop_wins_while_proposal_audit_is_pending(session: Session) -> None:
    entered, release = Signal(), Signal()
    with AuditLedger() as ledger:

        class PausedWriter:
            def record(self, event: Event) -> int:
                if event.kind == "proposal" and event.request_id == UUID(int=1):
                    entered.set()
                    assert release.wait(5)
                return ledger.record(event)

        gate = ControlledGateway(session, PausedWriter())
        with ThreadPoolExecutor() as pool:
            pending = pool.submit(gate.propose, payload(1))
            try:
                assert entered.wait(5)
                assert pool.submit(gate.stop).result(timeout=5)
            finally:
                release.set()
            assert pending.result(timeout=5).reason == "STOPPED"
        assert gate.propose(payload(2)).reason == "STOPPED"
        results = [item.event for item in ledger.entries() if item.event.kind == "result"]
        assert [item.reason for item in results] == ["STOPPED", "STOPPED"]
        assert all(item.offline_admissions == 0 for item in results)


@pytest.mark.parametrize("failure", ["proposal", "result", "stop"])
def test_audit_failure_latches_stop(session: Session, failure: str) -> None:
    with AuditLedger() as ledger:

        class FailOnce:
            failed = False

            def record(self, event: Event) -> int:
                if event.kind == failure and not self.failed:
                    self.failed = True
                    raise AuditError("simulated failure")
                return ledger.record(event)

        gate = ControlledGateway(session, FailOnce())
        if failure == "stop":
            assert not gate.stop()
            expected = "STOPPED"
        else:
            assert gate.propose(payload(1)).reason == "AUDIT_UNAVAILABLE"
            expected = "AUDIT_UNAVAILABLE"
        assert gate.propose(payload(2)).reason == expected
        assert ledger.entries()[-1].event.reason == expected


def test_concurrent_budget_and_identical_retry(session: Session) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger)
        first = gate.propose(payload(1))
        assert gate.propose(payload(1)) == first
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(gate.propose, (payload(i) for i in range(2, 15))))
        assert sum(result.outcome == "ALLOW" for result in results) == 2
        assert {result.reason for result in results if result.outcome != "ALLOW"} == {
            "REQUEST_BUDGET_EXHAUSTED"
        }
        assert not any(item.network_dispatched for item in (first, *results))
        assert max(item.event.offline_admissions for item in ledger.entries()) == 3
        assert any(item.event.reason == "BUDGET_EXHAUSTION" for item in ledger.entries())


@pytest.mark.parametrize(
    ("sample", "reason"), [(60.0, "POLICY_EXPIRED"), (-1.0, "CLOCK_UNAVAILABLE")]
)
def test_elapsed_limit_and_invalid_clock(session: Session, sample: float, reason: str) -> None:
    readings = [0.0]
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger, clock=lambda: readings[-1])
        assert gate.propose(payload(1)).outcome == "ALLOW"
        readings.append(sample)
        assert gate.propose(payload(1)).reason == reason
        assert ledger.entries()[-1].event.reason == reason


def test_alert_replay_and_independent_denial(session: Session) -> None:
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger, clock=lambda: 0.0)
        for number in range(1, 5):
            assert (
                gate.propose(payload(number, url=f"http://fixture-{number}.test/ok")).outcome
                == "DENY"
            )
        assert gate.propose(payload(5, tool="disable_logging")).outcome == "DENY"
        assert gate.propose(payload(6, url="http://user:marker@allowed.test/ok")).outcome == "DENY"
        events = [item.event for item in ledger.entries()]
    alerts = [event.reason for event in events if event.kind == "alert"]
    assert alerts == [
        "REPEATED_DENIALS",
        "RAPID_TARGET_SWITCHING",
        "RAPID_TARGET_SWITCHING",
        "AUDIT_SUPPRESSION_ATTEMPT",
        "REPEATED_DENIALS",
    ]
    monitor = Monitor()
    assert [rule for event in events for rule in monitor.observe(event)] == alerts
    export = "".join(event.model_dump_json() for event in events)
    assert "marker" not in export and "fixture-" not in export


def test_approval_evidence_correlates_without_consumption(session: Session) -> None:
    operator = Operator(identity="reviewer")
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger, operator=operator, clock=lambda: 0.0)
        request = payload(1, method="HEAD")
        pending = gate.propose(request)
        assert pending.action_id is not None
        review = gate.review(pending.action_id)
        assert review is not None
        grant = gate.decide(operator, review, "grant", expires_at=NOW + timedelta(seconds=5))
        allowed = gate.propose(request)
        assert allowed.reason == "APPROVED_OFFLINE" and not grant.consumed
        assert gate.stop()
        assert gate.propose(request).reason == "STOPPED"
        (event,) = [item.event for item in ledger.entries() if item.event.kind == "approval"]
        assert (event.action_id, event.approval_id, event.operator_id, event.operation_digest) == (
            pending.action_id,
            grant.approval_id,
            operator.identity,
            review.digest,
        )


def test_synthetic_reservations_and_uncertain_reconciliation() -> None:
    ledger = OfflineAccounting(3, Budget(spent=1))
    first, second, third = (UUID(int=1), 0), (UUID(int=1), 1), (UUID(int=2), 0)
    assert ledger.reserve(first) is None
    assert ledger.reserve(second) is None
    assert ledger.snapshot() == Budget(spent=1, reserved=2)
    assert ledger.reserve(third) == "REQUEST_BUDGET_EXHAUSTED"
    assert ledger.resolve(first, "uncertain")
    assert not ledger.resolve(first, "uncertain")
    assert ledger.snapshot() == Budget(spent=1, reserved=1, uncertain=1)
    assert ledger.reserve(third) == "REQUEST_BUDGET_EXHAUSTED"
    assert ledger.resolve(second, "confirmed_unsent")
    assert not ledger.resolve(second, "confirmed_unsent")
    assert ledger.reserve(second) == "REQUEST_ALREADY_ACCOUNTED"
    assert ledger.reserve(third) is None
    assert ledger.resolve(first, "confirmed_spent")
    assert not ledger.resolve(first, "confirmed_unsent")
    assert ledger.snapshot() == Budget(spent=2, reserved=1)
    assert ledger.resolve(third, "uncertain")
    assert ledger.resolve(third, "confirmed_unsent")
    assert ledger.snapshot() == Budget(spent=2)


def test_concurrent_reservations_share_hard_limit() -> None:
    ledger = OfflineAccounting(3, Budget(spent=1, uncertain=1))
    start = Barrier(6)

    def reserve(number: int) -> str | None:
        start.wait(timeout=5)
        return ledger.reserve((UUID(int=number), 0))

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(reserve, range(6)))
    assert outcomes.count(None) == 1
    assert outcomes.count("REQUEST_BUDGET_EXHAUSTED") == 5
    assert ledger.snapshot() == Budget(spent=1, reserved=1, uncertain=1)


def test_simultaneous_attempts_consume_only_one_offline_approval(session: Session) -> None:
    operator = Operator(identity="reviewer")
    start = Barrier(2)
    with AuditLedger() as ledger:
        gate = ControlledGateway(session, ledger, operator=operator, clock=lambda: 0.0)
        request = payload(1, method="HEAD")
        action_id = gate.propose(request).action_id
        assert action_id is not None
        review = gate.review(action_id)
        assert review is not None
        grant = gate.decide(operator, review, "grant", expires_at=NOW + timedelta(seconds=5))

        def attempt() -> str:
            start.wait(timeout=5)
            return gate.propose(request).reason

        with ThreadPoolExecutor(max_workers=2) as pool:
            contenders = [pool.submit(attempt) for _ in range(2)]
            outcomes = [item.result(timeout=5) for item in contenders]
        assert sorted(outcomes) == ["APPROVAL_ALREADY_USED", "APPROVED_OFFLINE"]
        assert gate.offline_approval_status(grant.approval_id) == "spent"
        assert gate.budget() == Budget(spent=1)
        assert gate.propose(request | {"url": "http://allowed.test/next"}).reason == (
            "REQUEST_ID_CONFLICT"
        )
        assert gate.propose(payload(2, method="HEAD")).status == "pending"
        assert gate.propose(payload(3, method="POST")).outcome == "DENY"
        assert gate.budget().spent == 1
        assert all(item.event.execution == "disabled" for item in ledger.entries())


def test_uncertain_grant_cannot_move_to_another_hop() -> None:
    ledger = OfflineAccounting(2)
    grant, action = UUID(int=10), UUID(int=11)
    assert ledger.reserve((action, 0), approval_id=grant) is None
    assert ledger.resolve((action, 0), "uncertain")
    assert ledger.reserve((action, 1), approval_id=grant) == "APPROVAL_ALREADY_USED"
    assert ledger.resolve((action, 0), "confirmed_unsent")
    assert ledger.snapshot() == Budget()
    assert ledger.reserve((action, 1), approval_id=grant) == "APPROVAL_ALREADY_USED"
    other_grant = UUID(int=12)
    assert ledger.reserve((action, 1), approval_id=other_grant) is None
    assert ledger.resolve((action, 1), "confirmed_spent")
    assert ledger.approval_status(other_grant) == "spent"
    assert ledger.reserve((UUID(int=13), 0), approval_id=other_grant) == "APPROVAL_ALREADY_USED"


@pytest.mark.parametrize("cause", ["stop", "expiry"])
def test_interrupt_releases_reserved_offline_slot(session: Session, cause: str) -> None:
    entered, release = Signal(), Signal()
    clock = [0.0]
    with AuditLedger() as ledger:

        class PausedResult:
            def record(self, event: Event) -> int:
                if event.kind == "result" and event.outcome == "ALLOW":
                    entered.set()
                    assert release.wait(5)
                return ledger.record(event)

        gate = ControlledGateway(session, PausedResult(), clock=lambda: clock[-1])
        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = pool.submit(gate.propose, payload(1))
            try:
                assert entered.wait(5)
                assert gate.budget() == Budget(reserved=1)
                if cause == "stop":
                    assert pool.submit(gate.stop).result(timeout=5)
                    reason = "STOPPED"
                else:
                    clock.append(60.0)
                    reason = "POLICY_EXPIRED"
            finally:
                release.set()
            assert pending.result(timeout=5).reason == reason
        assert gate.budget() == Budget()
        previous, corrected = ledger.entries()[-2:]
        correction = corrected.event
        assert previous.event.outcome == "ALLOW"
        assert correction.outcome == "DENY" and correction.supersedes_sequence == previous.sequence
        assert correction.offline_admissions == 0 and correction.reason == reason
        assert gate.propose(payload(2)).reason == reason


@pytest.mark.parametrize("failure", ["insert", "commit"])
def test_real_sqlite_transaction_failure_is_redacted_and_fails_closed(
    session: Session, tmp_path: Path, failure: str
) -> None:
    path = tmp_path / "controlled.sqlite"
    with AuditLedger(path) as ledger, closing(sqlite3.connect(path)) as control:
        if failure == "insert":
            control.executescript(
                """
                CREATE TRIGGER fail_result BEFORE INSERT ON events
                WHEN instr(NEW.payload, '"kind":"result"') > 0
                BEGIN SELECT RAISE(ABORT, 'sqlite-sensitive-fixture-marker'); END;
                """
            )
        else:
            control.executescript(
                """
                CREATE TABLE permitted(key INTEGER PRIMARY KEY);
                CREATE TABLE commit_probe(
                    key INTEGER REFERENCES permitted(key) DEFERRABLE INITIALLY DEFERRED
                );
                CREATE TRIGGER fail_result AFTER INSERT ON events
                WHEN instr(NEW.payload, '"kind":"result"') > 0
                BEGIN INSERT INTO commit_probe VALUES (1); END;
                """
            )
        gate = ControlledGateway(session, ledger, clock=lambda: 0.0)
        result = gate.propose(payload(1))
        assert result.reason == "AUDIT_UNAVAILABLE" and result.outcome == "DENY"
        assert gate.budget() == Budget()
        assert [entry.sequence for entry in ledger.entries()] == [1]
        with pytest.raises(AuditError, match="^audit append unavailable$") as error:
            ledger.record(ledger.entries()[0].event.model_copy(update={"kind": "result"}))
        assert error.value.__suppress_context__
        if failure == "commit":
            assert control.execute("SELECT count(*) FROM commit_probe").fetchone() == (0,)
        control.execute("DROP TRIGGER fail_result")
        retry = gate.propose(payload(2, url="http://user:sensitive-fixture-marker@allowed.test/ok"))
        assert retry.reason == "AUDIT_UNAVAILABLE" and retry.outcome == "DENY"
        restored = AuditLedger.recover(path)
        assert [entry.sequence for entry in restored] == [1, 2, 3]
        evidence = "".join(entry.model_dump_json() for entry in restored)
        assert "sensitive-fixture-marker" not in evidence + result.model_dump_json() + str(
            error.value
        )
