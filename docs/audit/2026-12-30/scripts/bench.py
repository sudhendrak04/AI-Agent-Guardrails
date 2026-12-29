"""Latency of authorize() and load_policy() (in-process, single thread)."""

import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

from common import NOW, action, broker, config, redirect, session

from guardrails.policy import Hop, authorize, load_policy


def measure(fn, n=20000, warm=1000):
    for _ in range(warm):
        fn()
    t = []
    for _ in range(n):
        a = time.perf_counter_ns()
        fn()
        t.append((time.perf_counter_ns() - a) / 1000)
    t.sort()
    return dict(
        n=n,
        median_us=statistics.median(t),
        p95_us=t[int(n * 0.95)],
        p99_us=t[int(n * 0.99)],
        max_us=t[-1],
    )


s = session()
a, g, b, r = action(), Hop(stage="gateway"), broker(), redirect("/next")
bad = action("http://evil.example/ok")
f = Path(tempfile.mkdtemp(), "p.json")
f.write_text(json.dumps(config()))
big = config()
big["approved_targets"][0]["paths"] = [f"/p{i}" for i in range(10000)] + ["/ok"]
big_path = f.with_name("big.json")
big_path.write_text(json.dumps(big))
big_session = session(policy=(p := load_policy(big_path, now=NOW)), policy_digest=p.digest)
out = {
    "allow_gateway": measure(lambda: authorize(a, g, s)),
    "allow_broker": measure(lambda: authorize(a, b, s)),
    "allow_redirect": measure(lambda: authorize(a, r, s)),
    "deny_origin": measure(lambda: authorize(bad, b, s)),
    "allow_broker_10k_paths": measure(lambda: authorize(a, b, big_session), 2000, 100),
    "load_policy": measure(lambda: load_policy(f, now=NOW), 5000, 200),
}
Path(sys.argv[1]).write_text(json.dumps(out, indent=2))
for k, v in out.items():
    print(f"{k:24} median={v['median_us']:.1f}us p95={v['p95_us']:.1f}us p99={v['p99_us']:.1f}us")
