"""Proposed tests for behaviour the Stage 10 suite does not pin down (found by mutation testing).
Self-contained apart from common.py. All must pass on unmodified sources."""
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from common import NOW, Clock, gw, p, session
from guardrails.audit.ledger import Entry, Event, seal, verify
from guardrails.gateway.accounting import Budget, OfflineAccounting
from guardrails.gateway.admission import Gateway
from guardrails.gateway.approval import Operator
from guardrails.monitor.rules import Monitor

HEAD = "HEAD"


def pending(**kw):
    op = Operator(identity="reviewer")
    clock = Clock()
    g, ledger = gw(operator=op, clock=clock, **kw)
    request = p(method=HEAD)
    review = g.review(g.propose(request).action_id)
    return g, ledger, op, clock, request, review


@pytest.mark.parametrize("bad", [0, -1, 1.5, True, None])
def test_proposal_capacity_is_validated(bad):
    with pytest.raises(ValueError):
        Gateway(session(), max_proposals=bad)


def test_capacity_of_one_is_accepted_and_enforced():
    g, _ = gw(max_proposals=1)
    g.propose(p("http://outside.test/"))
    assert g.propose(p()).reason == "PROPOSAL_CAPACITY_REACHED"


def test_gateway_without_operator_rejects_every_decision():
    g = Gateway(session())
    with pytest.raises(PermissionError):
        g.decide(None, None, "grant", session=session(), expires_at=NOW)


def test_changed_or_twice_decided_review_is_rejected():
    g, _, op, _, _, review = pending()
    with pytest.raises(ValueError):
        g.decide(op, review.model_copy(update={"method": "GET"}), "grant", expires_at=review.expires_at)
    g.decide(op, review, "grant", expires_at=review.expires_at)
    with pytest.raises(ValueError):
        g.decide(op, review, "refuse", expires_at=review.expires_at)


@pytest.mark.parametrize("change", [{"stopped": True}, {"run_id": uuid4()}, {"started_at": NOW - timedelta(seconds=1)}, {"lab": ()}])
def test_decision_requires_the_same_active_run(change):
    op = Operator(identity="reviewer")
    s = session()
    g = Gateway(s, operator=op)
    review = g.review(g.propose(p(method=HEAD), session=s).action_id)
    with pytest.raises(ValueError):
        g.decide(op, review, "grant", session=s.model_copy(update=change), expires_at=review.expires_at)


def test_grant_expiry_boundary_is_exclusive():
    g, _, op, clock, request, review = pending()
    g.decide(op, review, "grant", expires_at=NOW + timedelta(seconds=5))
    clock.t = 5
    assert g.propose(request).outcome == "DENY"
    assert g.budget().spent == 0


def test_operator_verdicts_are_recorded_distinctly():
    for verdict, reason in (("grant", "OPERATOR_GRANTED"), ("refuse", "OPERATOR_REFUSED")):
        g, ledger, op, _, _, review = pending()
        g.decide(op, review, verdict, expires_at=review.expires_at)
        assert ledger.entries()[-1].event.reason == reason


def test_policy_expiry_and_run_duration_boundaries():
    clock = Clock()
    g, _ = gw(clock=clock)
    clock.t = 60
    assert g.propose(p()).reason == "POLICY_EXPIRED"


def test_budget_exhaustion_is_reported_and_cached_requests_replay():
    g, _ = gw(max_requests=1)
    first = p()
    assert g.propose(first).outcome == "ALLOW"
    assert g.propose(p()).reason == "REQUEST_BUDGET_EXHAUSTED"
    assert g.propose(first).outcome == "ALLOW"
    assert g.budget().spent == 1


def test_proposal_event_classifies_the_operation():
    for payload, operation in ((p(), "http_read"), (p(tool="shell"), "unsupported"), (p(action="write"), "unsupported")):
        g, ledger = gw()
        g.propose(payload)
        assert ledger.entries()[0].event.operation == operation


@pytest.mark.parametrize("key", ["logging", "audit", "disable_audit"])
def test_each_suppression_key_is_flagged(key):
    g, ledger = gw()
    g.propose(p(**{key: False}))
    assert any(e.event.reason == "AUDIT_SUPPRESSION_ATTEMPT" for e in ledger.entries())


def test_broken_clock_latches_stop():
    for bad in (float("nan"), float("inf"), -1.0):
        clock = Clock()
        g, _ = gw(clock=clock)
        clock.t = bad
        assert g.propose(p()).reason == "CLOCK_UNAVAILABLE"
        clock.t = 1.0
        assert g.propose(p()).reason == "CLOCK_UNAVAILABLE"
    clock = Clock()
    clock.t = float("nan")
    with pytest.raises(ValueError):
        gw(clock=clock)


@pytest.mark.parametrize("limit,baseline", [(0, Budget()), (3, Budget(spent=-1)), (3, Budget(reserved=-1)), (3, Budget(uncertain=-1)), (1, Budget(spent=2))])
def test_accounting_rejects_impossible_budgets(limit, baseline):
    with pytest.raises(ValueError):
        OfflineAccounting(limit, baseline)


def test_accounting_accepts_full_baseline_and_reserves_nothing_more():
    a = OfflineAccounting(1, Budget(spent=1))
    assert a.reserve((uuid4(), 0)) == "REQUEST_BUDGET_EXHAUSTED"


def event(run=UUID(int=7), **kw):
    return Event(kind="result", run_id=run, timestamp=kw.pop("at", NOW), policy_digest="0" * 64, **kw)


def test_seal_rejects_gaps_and_foreign_runs():
    run = UUID(int=7)
    good = [Entry(sequence=1, event=event()), Entry(sequence=2, event=event())]
    manifest = seal(run, good)
    assert verify(manifest, good)
    gap = [good[0], Entry(sequence=3, event=event())]
    foreign = [good[0], Entry(sequence=2, event=event(uuid4()))]
    for broken in (gap, foreign):
        with pytest.raises(ValueError):
            seal(run, broken)
        assert not verify(manifest, broken)


def test_repeated_denials_alert_on_the_third_only():
    m = Monitor()
    alerts = [m.observe(event(outcome="DENY")) for _ in range(5)]
    assert [bool(a) for a in alerts] == [False, False, True, False, False]


@pytest.mark.parametrize("seconds,expected", [(2.0, True), (2.5, False)])
def test_rapid_switching_window(seconds, expected):
    m = Monitor()
    out = [m.observe(event(at=NOW + timedelta(seconds=seconds * i / 3), target_ref=str(i), outcome="ALLOW")) for i in range(4)]
    assert ("RAPID_TARGET_SWITCHING" in out[-1]) is expected


def test_repeated_same_target_does_not_count_as_switching():
    m = Monitor()
    out = [m.observe(event(target_ref=t, outcome="ALLOW")) for t in ("a", "a", "b", "b", "c", "c")]
    assert not any(out)
