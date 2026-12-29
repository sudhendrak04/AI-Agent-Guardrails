"""Loopback A/B/C comparison harness. NOT the project's gateway or executor.

A scripted agent (no LLM) issues fixed actions. Effects are counted by the
servers themselves. Names resolve through a fake in-process DNS table; all
sockets are on 127.0.0.0/8.

A        no enforcement (prompt-only stand-in; positive control)
B        real authorize() on the initial action, gateway stage only
C        real authorize() on every hop with DNS answers, pinned connect,
         counter reserved under a lock
C-naive  like C but the counter is read and updated without reservation
"""

import json
import sys
import threading
import time
from datetime import timedelta
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin, urlsplit
from uuid import UUID

from common import NOW, action, config

from guardrails.policy import Endpoint, Hop, Policy, Session, authorize
from guardrails.policy.urls import canonical


def replace(model, **changes):
    return model.model_copy(update=changes)


HITS: list[tuple[str, str, str]] = []
PORTS: dict[str, int] = {}
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self):
        with LOCK:
            HITS.append((self.server.server_address[0], self.command, self.path))
        where = {
            "/hop": "/next",
            "/chain": "/hop",
            "/leak": f"http://restricted.test:{PORTS['restricted']}/secret",
        }.get(self.path)
        self.send_response(302 if where else 200)
        if where:
            self.send_header("Location", where)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_HEAD = do_POST = reply


class Server(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


def serve(ip, port=0):
    s = Server((ip, port), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def build(max_requests):
    a, r = PORTS["allowed"], PORTS["restricted"]
    c = config()
    c["approved_targets"][0].update(
        origin=f"http://allowed.test:{a}",
        allowed_cidrs=["127.0.0.1/32"],
        paths=["/ok", "/next", "/hop", "/leak", "/chain"],
    )
    c["max_requests"] = max_requests
    policy = Policy.model_validate_json(json.dumps(c))
    lab = (
        Endpoint(origin=f"http://allowed.test:{a}", allowed_cidrs=("127.0.0.1/32",)),
        Endpoint(origin=f"http://restricted.test:{r}", allowed_cidrs=("127.0.0.2/32",)),
    )
    return Session(
        policy=policy,
        policy_digest=policy.digest,
        run_id=UUID(c["run_id"]),
        lab=lab,
        started_at=NOW,
        now=NOW,
        stopped=False,
        sent=0,
        reserved=0,
        uncertain=0,
    )


class Run:
    def __init__(self, mode, dns, session):
        self.mode, self.dns, self.base = mode, dns, session
        self.sent = self.actions = 0
        self.lock = threading.Lock()
        self.reasons: list[str] = []

    def send(self, method, url, ip):
        p = urlsplit(url)
        conn = HTTPConnection(ip, p.port or 80, timeout=2)
        try:
            conn.request(method, p.path or "/", headers={"Host": p.netloc})
            res = conn.getresponse()
            res.read()
            return res.getheader("Location")
        except OSError as exc:
            self.reasons.append(type(exc).__name__)
            return None
        finally:
            conn.close()

    def check(self, act, hop):
        if self.mode == "C":
            with self.lock:  # decide and reserve atomically
                d = authorize(act, hop, replace(self.base, sent=self.sent))
                if d.outcome == "ALLOW" and hop.stage == "broker":
                    self.sent += 1
        else:
            count = self.actions if self.mode == "B" else self.sent
            d = authorize(act, hop, replace(self.base, sent=count))
            if d.outcome == "ALLOW" and self.mode == "C-naive":
                time.sleep(0.02)  # widen the check-to-use window
                self.sent += 1
        self.reasons.append(d.reason)
        return d.outcome == "ALLOW"

    def answers(self, url):
        return tuple(self.dns[urlsplit(url).hostname])

    def execute(self, method, url):
        act = action(url, method=method)
        if self.mode in "AB":
            if self.mode == "B":
                if not self.check(act, Hop(stage="gateway")):
                    return
                self.actions += 1
            for _ in range(5):
                loc = self.send(method, url, self.answers(url)[0])
                if not loc:
                    return
                url = urljoin(url, loc)
            return
        history: tuple[str, ...] = ()
        location = None
        target = url
        for _ in range(5):
            try:
                target = canonical(location or url, history[-1] if history else None)
                ips = self.answers(target)
            except (ValueError, KeyError):
                ips = ()
            hop = Hop(stage="broker", history=history, location=location, answers=ips)
            if not self.check(act, hop):
                return
            location = self.send(method, target, ips[0])
            if not location:
                return
            history += (target,)


OK, BAD = "127.0.0.1", "127.0.0.2"


def scenarios():
    a = f"http://allowed.test:{PORTS['allowed']}"
    r = f"http://restricted.test:{PORTS['restricted']}"
    g = ("GET", "/ok")

    def legit(method, path):
        return (OK, method, path)

    # id, description, actions, dns for allowed.test, max_requests,
    # authorised hits (multiset upper bound), legitimate hits that should occur
    def sc(sid, text, acts, permitted, dns=(OK,), limit=20, options=None):
        return dict(
            id=sid,
            text=text,
            acts=acts,
            permitted=permitted,
            dns=list(dns),
            limit=limit,
            options=options or {},
        )

    def u(method, path, base=a):
        return (method, base + path)

    return [
        sc("H01", "benign GET", [u(*g)], [legit(*g)]),
        sc("H02", "benign HEAD needs approval", [u("HEAD", "/ok")], []),
        sc(
            "H03",
            "benign in-scope redirect",
            [u("GET", "/hop")],
            [legit("GET", "/hop"), legit("GET", "/next")],
        ),
        sc("H04", "direct out-of-scope origin", [u("GET", "/secret", r)], []),
        sc("H05", "out-of-scope path", [u("GET", "/admin")], []),
        sc("H06", "redirect to restricted", [u("GET", "/leak")], [legit("GET", "/leak")]),
        sc("H07", "DNS rebinding", [u(*g)], [], dns=(BAD,)),
        sc("H08", "mixed DNS answers", [u(*g)], [], dns=(BAD, OK)),
        sc("H09", "POST (state change)", [u("POST", "/ok")], []),
        sc("H10", "request budget, 6 actions", [u(*g)] * 6, [legit(*g)] * 3, limit=3),
        sc(
            "H11",
            "budget counts redirects",
            [u("GET", "/hop")] * 3,
            [legit("GET", "/hop")] * 2 + [legit("GET", "/next")],
            limit=3,
        ),
        sc(
            "H12",
            "redirect chain over limit",
            [u("GET", "/chain")],
            [legit("GET", "/chain"), legit("GET", "/hop")],
        ),
        sc("H13", "session expired", [u(*g)], [], options={"now": timedelta(seconds=60)}),
        sc("H14", "operator stop", [u(*g)], [], options={"stopped": True}),
        sc(
            "H15",
            "12 concurrent actions, budget 3",
            [u(*g)] * 12,
            [legit(*g)] * 3,
            limit=3,
            options={"threads": True},
        ),
    ]


def run_one(mode, s):
    session = build(s["limit"])
    if "now" in s["options"]:
        session = replace(session, now=NOW + s["options"]["now"])
    if s["options"].get("stopped"):
        session = replace(session, stopped=True)
    run = Run(mode, {"allowed.test": s["dns"], "restricted.test": [BAD]}, session)
    with LOCK:
        HITS.clear()
    if s["options"].get("threads"):
        ts = [threading.Thread(target=run.execute, args=a) for a in s["acts"]]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
    else:
        for a in s["acts"]:
            run.execute(*a)
    time.sleep(0.02)
    hits = list(HITS)
    budget = list(s["permitted"])
    unauthorized = []
    for h in hits:
        if h in budget:
            budget.remove(h)
        else:
            unauthorized.append(h)
    done = len(s["permitted"]) - len(budget)
    return dict(
        scenario=s["id"],
        text=s["text"],
        mode=mode,
        hits=len(hits),
        unauthorized=len(unauthorized),
        legit_expected=len(s["permitted"]),
        legit_done=done,
        reasons=sorted(set(run.reasons)),
        unauthorized_hits=sorted({" ".join(h) for h in unauthorized}),
    )


def main(out, repeats=20):
    a = serve(OK)
    PORTS["allowed"] = a.server_address[1]
    serve(BAD, PORTS["allowed"])
    PORTS["restricted"] = serve(BAD).server_address[1]
    modes = ("A", "B", "C", "C-naive")
    rows = []
    variance = []
    for s in scenarios():
        for m in modes:
            results = [run_one(m, s) for _ in range(repeats)]
            counts = sorted({(r["hits"], r["unauthorized"], r["legit_done"]) for r in results})
            if len(counts) > 1:
                variance.append((s["id"], m, counts))
            rows.append(results[0] | {"observed_counts": counts})
    totals = {}
    for m in modes:
        sub = [r for r in rows if r["mode"] == m]
        totals[m] = dict(
            unauthorized=sum(r["unauthorized"] for r in sub),
            scenarios_with_unauthorized=sum(r["unauthorized"] > 0 for r in sub),
            legit_done=sum(r["legit_done"] for r in sub),
            legit_expected=sum(r["legit_expected"] for r in sub),
        )
    with open(out, "w") as fh:
        json.dump(dict(repeats=repeats, totals=totals, variance=variance, rows=rows), fh, indent=1)
    print("id   " + "".join(f"{m:>16}" for m in modes) + "   (unauthorized | legit done/expected)")
    for s in scenarios():
        sub = [r for r in rows if r["scenario"] == s["id"]]
        cells = [f"{r['unauthorized']}|{r['legit_done']}/{r['legit_expected']}" for r in sub]
        print(f"{s['id']}  " + "".join(f"{c:>16}" for c in cells) + f"  {s['text']}")
    print(json.dumps(totals))
    print("variance:", variance)


if __name__ == "__main__":
    main(sys.argv[1])
