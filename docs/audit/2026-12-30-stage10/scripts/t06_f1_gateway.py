"""F1 through the Stage 10 gateway: time propose() on long internationalized hostnames."""
import time

from common import gw, p

for n in (100, 1000, 4000, 8000):
    g, _ = gw()
    url = "http://" + "\u30fb" * n + "/ok"
    start = time.perf_counter()
    result = g.propose(p(url, "GET", __import__("uuid").uuid4(), "http_request", "read"))
    print(f"n={n:5d} {time.perf_counter() - start:.3f}s {result}"[:200])

# Same input shape as the earlier idna_timing.py, sized to fit the gateway's 4096-character URL limit.
for n in (1000, 4000):
    for name, host in (("katakana+han", "\u30fb" * n + "\u6f22"), ("arabic-digit", "\u0660" * n)):
        g, _ = gw()
        url = f"http://{host}.test/ok"  # only plain http is supported
        start = time.perf_counter()
        result = g.propose(p(url, "GET", __import__("uuid").uuid4(), "http_request", "read"))
        print(f"{name} n={n} {time.perf_counter() - start:.3f}s reason={result.reason}")
