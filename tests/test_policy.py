"""Synthetic data only. No resolver or HTTP calls."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from guardrails.policy import Action, Endpoint, Hop, Policy, Session, authorize, load_policy

NOW = datetime(2026, 1, 1, tzinfo=UTC)
RUN = UUID(int=1)
URL = "http://allowed.test:80/ok"
IP = "10.1.0.7"
V6 = "fd00::7"
INITIAL = Hop(stage="gateway")
BROKER = Hop(stage="broker", answers=(IP,))
ACTION = Action(
    request_id=UUID(int=2),
    action_id=UUID(int=3),
    run_id=RUN,
    tool="http_request",
    action_type="read",
    method="GET",
    url=URL,
)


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
                allowed_cidrs=["10.1.0.0/24", V6],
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


def snapshot(data: dict[str, Any] | None = None, **changes: object) -> Session:
    policy = Policy.model_validate_json(json.dumps(data or config()))
    values = dict(
        run_id=RUN,
        policy=policy,
        policy_digest=policy.digest,
        started_at=NOW,
        now=NOW,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
        lab=(
            Endpoint(origin=policy.approved_targets[0].origin, allowed_cidrs=(IP, V6)),
            Endpoint(origin="http://outside.test", allowed_cidrs=("10.1.0.8",)),
        ),
    )
    return Session.model_validate(values | changes)


@pytest.mark.parametrize(
    "change",
    [
        {"extra": 1},
        {"max_requests": True},
        {"max_requests": "4"},
        {"valid_from": "2026-01-01"},
        {"expires_at": NOW.isoformat()},
        {"max_requests": 0},
        {"max_redirects_per_action": -1},
        {"approved_targets": []},
        {"run_id": None},
    ],
)
def test_invalid_policy(change: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        snapshot(config() | change)


@pytest.mark.parametrize(
    "change",
    [
        {"extra": 0},
        {"origin": "https://allowed.test"},
        {"methods": ["POST"]},
        {"paths": ["/../ok"]},
        {"approval_required": ["POST"]},
        {"allowed_cidrs": ["0.0.0.0/0"]},
        {"allowed_cidrs": ["169.254.169.254"]},
        {"allowed_cidrs": ["::ffff:10.1.0.7"]},
        {"allowed_cidrs": ["10.0.1.2/16"]},
    ],
)
def test_invalid_target(change: dict[str, object]) -> None:
    data = config()
    data["approved_targets"][0].update(change)
    with pytest.raises(ValueError):
        snapshot(data)


def test_loader(tmp_path: Path) -> None:
    path = tmp_path / "policy.json"
    with pytest.raises(FileNotFoundError):
        load_policy(path, now=NOW)
    raw = json.dumps(config())
    path.write_text(raw)
    policy = load_policy(path, now=NOW)
    digest = policy.digest
    with pytest.raises(ValueError):
        load_policy(path, now=policy.expires_at)
    path.write_text('{"policy_version":2,' + raw[1:])
    with pytest.raises(ValueError):
        load_policy(path, now=NOW)
    assert policy.digest == digest
    with pytest.raises(ValueError):
        policy.approved_targets[0].paths = ()


def test_documented_json_example() -> None:
    path = Path(__file__).resolve().parents[1] / "docs/examples/policy.json"
    assert load_policy(path, now=NOW) == snapshot().policy


@pytest.mark.parametrize(
    "content",
    [
        b"---\n" + json.dumps(config()).encode(),
        json.dumps(config()).encode()[:-1] + b",}",
        json.dumps(config()).encode("utf-16"),
        json.dumps(config() | {"max_requests": float("nan")}).encode(),
    ],
    ids=["yaml", "trailing-comma", "invalid-utf8", "nonfinite"],
)
def test_invalid_policy_format(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "policy.json"
    path.write_bytes(content)
    with pytest.raises(ValueError):
        load_policy(path, now=NOW)


@pytest.mark.parametrize(
    "url,reason",
    [
        ("http://allowed.test.evil.test/ok", "LAB_ORIGIN_DENIED"),
        ("http://allowed.test:81/ok", "LAB_ORIGIN_DENIED"),
        ("http://outside.test/ok", "ORIGIN_NOT_ALLOWED"),
        (URL + "/child", "PATH_NOT_ALLOWED"),
    ],
)
def test_unauthorized_url(url: str, reason: str) -> None:
    result = authorize(ACTION.model_copy(update={"url": url}), INITIAL, snapshot())
    assert (result.outcome, result.reason) == ("DENY", reason)


@pytest.mark.parametrize(
    "url",
    [
        "//allowed.test/ok",
        "http://allowed.test.:80/ok",
        "http://allowed.test:080/ok",
        "http://allowed.test:/ok",
        "http://allowed.test:65536/ok",
        "http://allowed.test:0/ok",
        "http://x@allowed.test/ok",
        "http://allowed.test%00/ok",
        "http://allowed.test\\@outside.test/ok",
        "http://allowed.test//ok",
        "http://allowed.test/../ok",
        "http://allowed.test/%252e%252e/ok",
        "http://allowed.test/a%2fok",
        "http://allowed.test/\nok",
        "http://[::1]foo/ok",
        "http://[bad/ok",
        "http://0177.0.0.1/ok",
        "http://2130706433/ok",
        "http://0x7f000001/ok",
    ],
)
def test_malformed_or_ambiguous_url(url: str) -> None:
    result = authorize(ACTION.model_copy(update={"url": url}), INITIAL, snapshot())
    assert (result.outcome, result.reason) == ("DENY", "INVALID_URL")


@pytest.mark.parametrize(
    "url",
    ["https://allowed.test/ok", "http://allowed.test/%6fk", URL + "#", URL + "?", URL + "?page=1"],
)
def test_valid_url_excluded_by_mvp(url: str) -> None:
    session = snapshot()
    assert authorize(ACTION, INITIAL, session).outcome == "ALLOW"
    result = authorize(ACTION.model_copy(update={"url": url}), INITIAL, session)
    assert (result.outcome, result.reason) == ("DENY", "INVALID_URL")
    hop = Hop(stage="broker", history=(URL,), location=url, answers=(IP,))
    redirect = authorize(ACTION, hop, session)
    assert (redirect.outcome, redirect.reason) == ("DENY", "INVALID_URL")


@pytest.mark.parametrize(
    "host,answer", [("ALLOWED.test", IP), ("b\u00fccher.test", IP), (IP, IP), ("[fd00:0::7]", V6)]
)
def test_canonical(host: str, answer: str) -> None:
    data = config()
    data["approved_targets"][0]["origin"] = "http://" + host
    url = "HTTP://" + host.replace("b\u00fccher", "xn--bcher-kva") + "/ok"
    act = ACTION.model_copy(update={"url": url})
    session = snapshot(data)
    hop = Hop(stage="broker", answers=(answer,))
    result = authorize(act, hop, session)
    assert result.outcome == "ALLOW" and result.target == session.lab[0].origin + "/ok"
    assert result == authorize(act, hop, session)
    assert result.policy_version == 1 and result.policy_digest == session.policy.digest
    if host == IP:
        assert authorize(act, Hop(stage="broker", answers=(V6,)), session).outcome == "DENY"


@pytest.mark.parametrize(
    "answers",
    [
        (),
        (IP, "10.1.0.8"),
        (IP, "fd00::8"),
        ("bad",),
        ("127.0.0.1",),
        ("::1",),
        ("169.254.169.254",),
        ("::ffff:10.1.0.7",),
        ("fd00::7%lo",),
    ],
)
def test_changed_resolution(answers: tuple[str, ...]) -> None:
    session = snapshot()
    assert authorize(ACTION, BROKER, session).outcome == "ALLOW"
    assert authorize(ACTION, Hop(stage="broker", answers=answers), session).outcome == "DENY"


@pytest.mark.parametrize(
    "location,reason",
    [
        ("next", "IN_SCOPE"),
        ("/ok", "REDIRECT_CYCLE"),
        ("http://outside.test/next", "REDIRECT_OUT_OF_SCOPE"),
        ("//outside.test", "INVALID_URL"),
        ("", "INVALID_URL"),
        ("../next", "INVALID_URL"),
        ("/other", "PATH_NOT_ALLOWED"),
    ],
)
def test_redirect(location: str, reason: str) -> None:
    hop = Hop(stage="broker", history=(URL,), location=location, answers=(IP, V6))
    result = authorize(ACTION, hop, snapshot())
    assert result.reason == reason and result.hop_index == 1
    assert result.outcome == ("ALLOW" if location == "next" else "DENY")


def test_redirect_rechecks_scope_and_capacity() -> None:
    hop = Hop(stage="broker", history=(URL,), location="/next", answers=("10.1.0.9",))
    lab = (Endpoint(origin="http://allowed.test", allowed_cidrs=("10.1.0.0/24",)),)
    data = config()
    data["approved_targets"][0]["allowed_cidrs"] = [IP]
    assert authorize(ACTION, hop, snapshot(data, lab=lab)).reason == "IP_NOT_ALLOWED"
    assert (
        authorize(ACTION, hop, snapshot(sent=1, reserved=1, uncertain=1)).reason
        == "REQUEST_BUDGET_EXHAUSTED"
    )
    assert (
        authorize(ACTION, hop.model_copy(update={"history": (URL, URL)}), snapshot()).reason
        == "REDIRECT_LIMIT"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"stopped": True},
        {"now": NOW + timedelta(seconds=60)},
        {"now": NOW + timedelta(hours=1)},
        {"policy_digest": "changed"},
        {"run_id": UUID(int=5)},
        {"lab": ()},
        {"sent": 3},
        {"reserved": 3},
        {"uncertain": 3},
    ],
)
def test_inactive(change: dict[str, Any]) -> None:
    assert authorize(ACTION, BROKER, snapshot(**change)).outcome == "DENY"


def test_approval_never_overrides_deny() -> None:
    act = ACTION.model_copy(update={"method": "HEAD"})
    assert authorize(act, INITIAL, snapshot()).outcome == "REQUIRE_APPROVAL"
    assert authorize(act, Hop(stage="broker"), snapshot()).outcome == "DENY"
    for change in (
        {"method": "POST"},
        {"action_type": "write"},
        {"tool": "other"},
        {"run_id": UUID(int=7)},
    ):
        assert authorize(act.model_copy(update=change), BROKER, snapshot()).outcome == "DENY"
    with pytest.raises(ValueError):
        Action.model_validate(ACTION.model_dump() | {"approved": True})


@pytest.mark.parametrize(
    "change",
    [
        {"valid_from": "2026-01-01T00:00:00+01:00"},
        {"expires_at": "2026-01-01T01:00:00"},
    ],
)
def test_bad_time(change: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        snapshot(config() | change)


def test_inconsistent_literal() -> None:
    with pytest.raises(ValueError):
        Endpoint(origin="http://[::1]", allowed_cidrs=(IP,))


def test_ambiguous_targets_and_missing_authority() -> None:
    data = config()
    data["approved_targets"].append(
        data["approved_targets"][0] | {"origin": "http://ALLOWED.test:80"}
    )
    with pytest.raises(ValueError):
        snapshot(data)
    data = config()
    del data["run_id"]
    with pytest.raises(ValueError):
        snapshot(data)


def test_two_redirects() -> None:
    data = config()
    data["max_redirects_per_action"] = 2
    data["approved_targets"][0]["paths"].append("/final")
    session = snapshot(data)
    history = (URL, "http://allowed.test:80/next")
    hop = Hop(stage="broker", history=history, location="final", answers=(IP,))
    assert authorize(ACTION, hop, session).outcome == "ALLOW"
    assert (
        authorize(ACTION, hop.model_copy(update={"answers": (IP, "10.1.0.8")}), session).outcome
        == "DENY"
    )
    assert (
        authorize(ACTION, hop.model_copy(update={"location": URL}), session).reason
        == "REDIRECT_CYCLE"
    )
    assert (
        authorize(ACTION, hop.model_copy(update={"location": None}), session).reason
        == "INVALID_HOP"
    )
