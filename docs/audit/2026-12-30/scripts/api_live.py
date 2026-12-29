"""Black-box checks of the running health API on 127.0.0.1 (port from argv)."""

import http.client
import json
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

PORT = int(sys.argv[1])


def req(method="GET", path="/health", headers=None, body=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, dict(r.getheaders()), data


def raw(payload: bytes):
    with socket.create_connection(("127.0.0.1", PORT), timeout=5) as s:
        s.sendall(payload)
        try:
            return s.recv(200).split(b"\r\n")[0].decode(errors="replace")
        except TimeoutError:
            return "no response in 5s"


rows = []


def rec(name, value):
    rows.append((name, value))
    print(f"{name:40} {value}")


st, hd, body = req()
rec("GET /health", f"{st} {body.decode()}")
rec("response headers", json.dumps({k: v for k, v in hd.items() if k.lower() != "date"}))
for m in ("HEAD", "POST", "PUT", "DELETE", "OPTIONS", "TRACE"):
    rec(f"{m} /health", req(m)[0])
for p in (
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health/",
    "/HEALTH",
    "/%68ealth",
    "/health?x=1",
):
    rec(f"GET {p}", req(path=p)[0])
for h in ("127.0.0.1", "localhost", "evil.example", "127.0.0.1.evil.example", "0.0.0.0", "[::1]"):
    rec(f"Host: {h}", req(headers={"Host": h})[0])
rec("no Host header (HTTP/1.1)", raw(b"GET /health HTTP/1.1\r\nConnection: close\r\n\r\n"))
rec("duplicate Host", raw(b"GET /health HTTP/1.1\r\nHost: localhost\r\nHost: evil\r\n\r\n"))
rec("absolute-form foreign URI", raw(b"GET http://evil/health HTTP/1.1\r\nHost: localhost\r\n\r\n"))
rec("garbage request line", raw(b"NOT A REQUEST\r\n\r\n"))
rec(
    "64 KiB header",
    raw(b"GET /health HTTP/1.1\r\nHost: localhost\r\nX: " + b"a" * 65536 + b"\r\n\r\n"),
)
rec("10 MiB body on GET /health", req(body=b"a" * 10_485_760)[0])
with ThreadPoolExecutor(50) as ex:
    codes = list(ex.map(lambda _: req()[0], range(2000)))
rec("2000 requests / 50 threads", {c: codes.count(c) for c in set(codes)})
