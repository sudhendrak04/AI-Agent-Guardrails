"""Fuzz propose() against an independent allow oracle; hostname timing."""
import time, warnings
from urllib.parse import urlsplit
from hypothesis import HealthCheck, given, settings, strategies as st
from common import *  # noqa: F403

def oracle(d):
    """Necessary conditions for ALLOW, written without using the tool's URL code."""
    u = urlsplit(d["url"])
    return (u.scheme.lower() == "http" and "@" not in u.netloc and (u.hostname or "").rstrip(".") == "allowed.test"
            and u.port in (None, 80) and u.path in ("/ok", "/next") and d["method"] == "GET"
            and d["tool"] == "http_request" and d["action_type"] == "read")
piece = st.sampled_from(["http", "https", "HTTP", "ftp", "://", ":/", "//", "allowed.test", "ALLOWED.test", "allowed.test.",
    "outside.test", "allowed.test.evil", "@", ":", "80", "8080", "080", "/", "ok", "next", "..", ".", "%2e", "%2f", "%00",
    "\\", "?", "#", " ", "\t", "\n", "。", "．", "ａ", "ⓐ", "\u200d", "\ud800", "[", "]", "127.0.0.1", "0x7f.1"])
url = st.one_of(st.lists(piece, min_size=1, max_size=12).map("".join),
    st.tuples(st.sampled_from(["http://", "HTTP://"]), st.sampled_from(["allowed.test", "allowed.test.", "Allowed.Test", "outside.test"]),
              st.sampled_from(["", ":80", ":81", ":"]), st.sampled_from(["/ok", "/next", "/ok/", "/OK", "/ok/..", "/o%6b"]),
              st.sampled_from(["", "?a=1", "#f", " "])).map("".join), st.text(max_size=60))
payload = st.fixed_dictionaries({"request_id": st.uuids(),
    "tool": st.sampled_from(["http_request", "shell", "HTTP_REQUEST"]), "action_type": st.sampled_from(["read", "write"]),
    "method": st.sampled_from(["GET", "HEAD", "POST", "get", "DELETE"]), "url": url})
stats = {"n": 0, "allow": 0, "false_allow": [], "exc": []}
@settings(max_examples=20000, deadline=None, database=None, suppress_health_check=list(HealthCheck))
@given(payload)
def fuzz(d):
    g, l = gw(); stats["n"] += 1
    try: r = g.propose(d)
    except Exception as e: stats["exc"].append((type(e).__name__, d)); return
    finally: l.__exit__(None, None, None)
    if r.outcome == "ALLOW":
        stats["allow"] += 1
        if not oracle(d): stats["false_allow"].append(d["url"])
fuzz()
assert stats["allow"] > 50, "vacuous fuzz: too few allows"
check("FZ1", "no ALLOW outside the oracle", not stats["false_allow"], f"{stats['n']} inputs, {stats['allow']} allows, false={sorted(set(stats['false_allow']))[:8]}")
check("FZ2", "no exception from any fuzzed payload", not stats["exc"], f"{len(stats['exc'])}: {stats['exc'][:2]}")
for i, junk in enumerate((None, 5, "x", [], {1: 2}, {"url": object()}, {("a",): 1}, b"{}")):
    g, l = gw()
    try: r = g.propose(junk); check(f"JK{i}", f"junk {type(junk).__name__} {str(junk)[:20]} denied", r.outcome != "ALLOW", r.reason)
    except Exception as e: check(f"JK{i}", f"junk {type(junk).__name__} {str(junk)[:20]} denied", False, f"raised {type(e).__name__}")
for n in (250, 1000, 2000, 4000):
    host = ".".join(["ü" * 1] * (n // 2)); g, l = gw()
    t = time.perf_counter(); r = g.propose(p(f"http://{host}/ok")); dt = time.perf_counter() - t
    a = "a" * n; t = time.perf_counter(); g.propose(p(f"http://{a}/ok")); da = time.perf_counter() - t
    print(f"      hostname {len(host)} chars unicode: {dt*1000:.1f} ms ({r.reason}); ascii label {n}: {da*1000:.1f} ms")
print("\nGAPS:", findings)
