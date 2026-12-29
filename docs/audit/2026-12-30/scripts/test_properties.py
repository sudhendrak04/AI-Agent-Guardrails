"""Property-based / fuzz tests (Hypothesis) and differential URL parsing."""

from datetime import timedelta
from urllib.parse import urlsplit

import httpx
import urllib3
from common import NOW, action, redirect, session
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from guardrails.policy import Hop, authorize
from guardrails.policy.urls import canonical

N = settings(max_examples=20000, deadline=None, suppress_health_check=list(HealthCheck))
atoms = st.sampled_from(
    ["http", "HTTP", "https", ":", "/", "//", ".", "..", "@", "?", "#", "%", "\\", "[", "]", " "]
    + ["allowed", "test", "evil", "ok", "next", "127", "0x7f", "1", "80", "-", "_", "~", "ffff"]
    + ["。", "．", "／", "ａ", "K", "ß", "é", "а", "​", "\x00", "\n", "::", "fd00"]
)
junk = st.one_of(st.lists(atoms, max_size=14).map("".join), st.text(max_size=60))
hostish = st.builds(
    lambda h, p, q: "http://" + h + p + q,
    st.lists(atoms, min_size=1, max_size=6).map("".join),
    st.sampled_from(["", ":80", ":8080", ":080", ":0"]),
    st.sampled_from(["/ok", "/", "", "/ok/..", "/next"]),
)
urls = st.one_of(junk, hostish)


def accepted(raw, base=None):
    try:
        return canonical(raw, base)
    except ValueError:
        return None


@N
@given(urls, st.sampled_from([None, "http://allowed.test:80/ok"]))
def test_canonical_only_raises_valueerror(raw, base):
    accepted(raw, base)


@N
@given(urls)
def test_canonical_idempotent(raw):
    out = accepted(raw)
    if out is not None:
        assert canonical(out) == out


@N
@given(urls)
def test_accepted_url_agrees_with_other_parsers(raw):
    out = accepted(raw)
    if out is None:
        return
    mine = urlsplit(out)
    h = httpx.URL(raw)
    assert (h.raw_host.decode().strip("[]"), h.port or 80, h.path) == (
        mine.hostname,
        mine.port,
        mine.path,
    ), ("httpx", raw, out, str(h))
    u = urllib3.util.parse_url(raw)
    host = (u.host or "").strip("[]").lower()
    if host.isascii() and ":" not in host:
        assert (host, u.port or 80, u.path or "/") == (mine.hostname, mine.port, mine.path), (
            "urllib3",
            raw,
            out,
        )


@N
@given(urls, st.booleans())
def test_authorize_total_and_allow_is_sound(raw, is_redirect):
    a = action() if is_redirect else action(raw)
    h = redirect(raw) if is_redirect else Hop(stage="broker", answers=("10.1.0.7",))
    d = authorize(a, h, session())
    if d.outcome == "ALLOW":
        assert d.target in {"http://allowed.test:80/ok", "http://allowed.test:80/next"}


@N
@given(st.lists(st.one_of(st.ip_addresses().map(str), st.text(max_size=20)), max_size=4))
def test_dns_allow_requires_all_answers_in_scope(answers):
    d = authorize(action(), Hop(stage="broker", answers=tuple(answers)), session())
    if d.outcome == "ALLOW":
        assert all(x.startswith("10.1.0.") or x.lower().startswith("fd00:") for x in answers)


@N
@given(
    st.integers(0, 10), st.integers(0, 10), st.integers(0, 10), st.integers(0, 200), st.booleans()
)
def test_session_limits(sent, reserved, uncertain, secs, stopped):
    s = session(
        sent=sent,
        reserved=reserved,
        uncertain=uncertain,
        now=NOW + timedelta(seconds=secs),
        stopped=stopped,
    )
    d = authorize(action(), Hop(stage="broker", answers=("10.1.0.7",)), s)
    assert (d.outcome == "ALLOW") == (not stopped and sent + reserved + uncertain < 3 and secs < 60)
