"""Black-box tests of the public surfaces: HTTP API over a real socket, and the demo CLI."""
import http.client, json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path

PY = sys.executable
res = []
def check(name, ok, detail=""):
    res.append(ok); print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
code = ("import uvicorn;from guardrails.api.app import create_app;"
        f"uvicorn.run(create_app(),host='127.0.0.1',port={port},log_level='warning',proxy_headers=False,server_header=False,ws='none')")
srv = subprocess.Popen([PY, "-c", code])
def req(method, path, headers=None, body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse(); data = r.read(200); c.close()
    return r.status, data, dict(r.getheaders())
try:
    for _ in range(50):
        try: req("GET", "/health"); break
        except OSError: time.sleep(0.1)
    st, d, h = req("GET", "/health")
    check("GET /health 200, execution disabled", st == 200 and json.loads(d)["execution_enabled"] is False, d.decode())
    check("no server header", "server" not in {k.lower() for k in h})
    for host in ["evil.example", "127.0.0.1.evil.example", "localhost.evil.example", "[::1]", "0.0.0.0"]:
        st = req("GET", "/health", {"Host": host})[0]
        check(f"Host {host} rejected", st == 400, str(st))
    for p in ["/docs", "/redoc", "/openapi.json", "/health/", "/", "/../etc/passwd", "/%2e%2e/health"]:
        st = req("GET", p)[0]
        check(f"GET {p} not served", st == 404, str(st))
    for m in ["POST", "PUT", "DELETE", "PATCH", "OPTIONS", "TRACE"]:
        st = req(m, "/health")[0]
        check(f"{m} /health refused", st == 405, str(st))
    st = req("POST", "/health", body=b"x" * 5_000_000)[0]
    check("5 MB body refused without error", st == 405, str(st))
    try: st = req("GET", "/health", {"X-Big": "a" * 200_000})[0]
    except ConnectionError as e: st = type(e).__name__
    check("200 kB header refused", st in (400, 431, "ConnectionResetError"), str(st))
    check("server still healthy afterwards", req("GET", "/health")[0] == 200)
finally:
    srv.terminate(); srv.wait(timeout=10)

def cli(*a):
    return subprocess.run([PY, "-m", "guardrails.agent_adapter.demo", *a], capture_output=True, text=True, timeout=30)
for wf in ("authorized", "denied"):
    r = cli(wf)
    check(f"demo {wf} exit 0", r.returncode == 0)
    print(r.stdout)
    mask = lambda t: __import__("re").sub(r'"action_id": "[^"]+"', "id", t)
    check(f"demo {wf} deterministic apart from action_id", mask(cli(wf).stdout) == mask(r.stdout))
r = cli("authorized", "--adapter", "external-llm"); check("external-llm adapter refused", r.returncode == 2)
with tempfile.TemporaryDirectory() as t:
    p = Path(t) / "a.db"
    r = cli("denied", "--audit-file", str(p)); check("audit file written", r.returncode == 0 and p.stat().st_size > 0)
    import sqlite3
    db = sqlite3.connect(p)
    tables = [x for (x,) in db.execute("select name from sqlite_master where type='table'")]
    print("tables", tables, {t_: db.execute(f"select count(*) from {t_}").fetchone()[0] for t_ in tables})
    print("file mode", oct(p.stat().st_mode & 0o777))
    before = p.read_bytes()
    r = cli("authorized", "--audit-file", str(p))
    check("existing audit file not overwritten", r.returncode != 0 and p.read_bytes() == before)
    print("stderr tail:", r.stderr.strip().splitlines()[-1][:160])
print(f"{sum(res)}/{len(res)} checks passed")
