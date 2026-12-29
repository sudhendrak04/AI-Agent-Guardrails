"""Local timing of canonical() on long internationalised hostnames (CVE-2026-45409)."""

import time

import idna

from guardrails.policy.urls import canonical

print("idna", idna.__version__)
for label, unit, tail in (
    ("arabic-indic digit", "\u0660", ""),
    ("katakana middle dot", "\u30fb", "\u6f22"),
    ("ascii control", "a", ""),
):
    for n in (100, 1000, 4000, 8000):
        url = "http://" + unit * n + tail + "/"
        start = time.perf_counter()
        try:
            canonical(url)
            result = "accepted"
        except ValueError:
            result = "ValueError"
        print(f"{label:22} n={n:<6} {time.perf_counter() - start:8.4f}s {result}")
