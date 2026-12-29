"""Proposed regression tests for mutants that survived the existing suite."""

import json
from datetime import timedelta

import pytest
from common import NOW, action, broker, config, session

from guardrails.policy import Endpoint, Hop, Policy, authorize, load_policy
from guardrails.policy.urls import canonical, hostname

OK = "http://allowed.test:80/ok"
NEXT = "http://allowed.test:80/next"
IPS = ("10.1.0.7",)


def reason(a=None, h=None, s=None):
    return authorize(a or action(), h or broker(), s or session()).reason


def policy_session(**overrides):
    changes = {k: overrides.pop(k) for k in list(overrides) if k in config()}
    p = Policy.model_validate_json(json.dumps(config() | changes))
    return session(policy=p, policy_digest=p.digest, **overrides)


@pytest.mark.parametrize(
    "start,now",
    [(NOW - timedelta(seconds=1), NOW), (NOW + timedelta(seconds=2), NOW + timedelta(seconds=1))],
)
def test_invalid_start(start, now):
    assert reason(s=session(started_at=start, now=now)) == "INVALID_START"


def test_policy_run_differs_from_session_and_action():
    other = "00000000-0000-0000-0000-000000000009"
    assert reason(s=policy_session(run_id=other)) == "RUN_MISMATCH"


def test_expiry_boundary_independent_of_duration():
    s = policy_session(max_duration_seconds=10**6, now=NOW + timedelta(hours=1))
    assert reason(s=s) == "POLICY_EXPIRED"


@pytest.mark.parametrize(
    "hop",
    [
        Hop(stage="broker", location="/next", answers=IPS),
        Hop(stage="broker", history=(OK,), answers=IPS),
        Hop(stage="gateway", history=(OK,), location="/next"),
        Hop(stage="gateway", answers=IPS),
    ],
)
def test_malformed_hop(hop):
    assert reason(h=hop) == "INVALID_HOP"


@pytest.mark.parametrize(
    "history",
    [(NEXT,), (OK, OK), (OK, "HTTP://allowed.test/next")],
)
def test_invalid_history(history):
    s = policy_session(max_redirects_per_action=5)
    h = Hop(stage="broker", history=history, location="/zzz", answers=IPS)
    assert reason(h=h, s=s) == "INVALID_HISTORY"


def test_empty_dns_reason():
    assert reason(h=broker(())) == "DNS_UNRESOLVED"


@pytest.mark.parametrize(
    "origin",
    ["http://allowed.test/x", "http://allowed.test/x/", "http://allowed.test//"],
)
def test_origin_must_not_carry_a_path(origin):
    with pytest.raises(ValueError):
        Endpoint(origin=origin, allowed_cidrs=("10.1.0.0/24",))


@pytest.mark.parametrize("cidr", ["fd00::%1/128", "fd00::7%eth0"])
def test_zone_identifier_in_cidr_rejected(cidr):
    with pytest.raises(ValueError):
        Endpoint(origin="http://allowed.test", allowed_cidrs=(cidr,))


def test_approval_method_must_be_allowed():
    data = config()
    data["approved_targets"][0]["methods"] = ["GET"]
    with pytest.raises(ValueError):
        Policy.model_validate_json(json.dumps(data))


def test_loader_rejects_not_yet_valid(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps(config()))
    with pytest.raises(ValueError):
        load_policy(f, now=NOW - timedelta(seconds=1))


@pytest.mark.parametrize("host", ["", "allowed.test.", "allowed%2e", "under_score.test", "-a.test"])
def test_bad_hostnames(host):
    with pytest.raises(ValueError):
        hostname(host)


@pytest.mark.parametrize(
    "url",
    [
        "http://[::1]x/ok",
        "http://x[::1]/ok",
        "http://[fe80::1]]/ok",
        "http://allowed.test:80:1/ok",
        "http://allowed.test/a b",
        "http://allowed.test/a\x00",
        "http://allowed.test/a\u00a0",
    ],
)
def test_bad_urls(url):
    with pytest.raises(ValueError):
        canonical(url)
