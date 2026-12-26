"""Evidence shared by the independent P13A cases. Each comparison is one case."""
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import socket
from threading import Thread
from time import monotonic, sleep, time_ns

import psycopg
import uvicorn
from urllib.request import build_opener, ProxyHandler, HTTPCookieProcessor, Request
from urllib.error import HTTPError

from app.settings import connect, ROOT
from tests.fixtures import password_for

VERSION = "P17"
PROFILE = "p13a"
BASE = ROOT.parent / "NewDouban-materials" / "test-runs"
DB = "douban_p13a"
NAMES = ["guest", "jia", "yi", "bing", "p13ajia", "p13ayi"]
GROUPS = {
    "T1": "R1.1–3", "T2": "R2.1–4", "T3": "R3.1–4", "T4": "R4.1–8",
    "T5": "R2.1 R4.1–2 R6.2 R7.1 R8.1–2", "T6": "R4.1–5 R5.1–4",
    "T7a": "R6.1–5", "T7b": "R7.1–3", "T7c": "R8.1–5", "C": "R4.1",
}


def connection(role="app"):
    for attempt in range(3):
        try:
            db = connect(PROFILE, role)
            break
        except psycopg.OperationalError:
            if attempt == 2:
                raise
            print("RETRY database connection", attempt + 1, flush=True)
            sleep(.25 * (attempt + 1))
    if db.execute("SELECT current_database()").fetchone() != (DB,):
        db.close()
        raise RuntimeError("Unexpected database")
    return db


def read(statement, args=()):
    with connection() as db:
        rows = db.execute(statement, args).fetchall()
    log.action(sql=statement, params=args, rows=rows)
    return rows


def dumps(value):
    return json.dumps(value, ensure_ascii=False, default=str, separators=(",", ":"))


class Evidence:
    def __init__(self):
        self.rows, self.steps = [], []
        self.counts = Counter()

    def start(self, directory):
        with connection() as db:
            pg = db.execute("SHOW server_version").fetchone()[0]
        self.env = f"{VERSION} / {DB} / PostgreSQL {pg} / {platform.system()} / Python {platform.python_version()} / psycopg {psycopg.__version__} / uvicorn {uvicorn.__version__} / DB connect timeout {os.getenv('NEWDOUBAN_CONNECT_TIMEOUT','5')}s"
        print(self.env)
        self.out = BASE / directory
        if self.out.resolve().parent != BASE.resolve():
            raise ValueError("Choose a new directory inside P13A")
        self.out.mkdir(parents=True)
        self.stream = (self.out/"cases.jsonl").open("x", encoding="utf8")

    def group(self, name, pre):
        self.name = name
        self.pre = pre
        self.steps.clear()
        self.since = len(self.rows)
        self.started = time_ns() // 1_000_000
        print(name, pre)

    def action(self, **kwargs):
        self.steps.append(kwargs)

    def verify(self, label, expected, actual, *, case_id=None):
        self.counts[self.name] += 1
        case = case_id or f"{self.name}-{self.counts[self.name]:02}"
        ok = expected == actual
        end = time_ns() // 1_000_000
        row = dict(case=case, start=self.started, stop=end, requirement=GROUPS[self.name], environment=self.env,
                   pre=self.pre, after=self.rows[-1]["case"] if len(self.rows)>self.since else None,
                   operation=label, steps=self.steps, expected=expected, actual=actual,
                   result="PASS" if ok else "FAIL", evidence=f"cases.jsonl#L{len(self.rows)+1}")
        print(dumps(row), file=self.stream, flush=True)
        self.steps = []
        self.rows.append(row)
        self.started = end
        print(case, row["result"], label)
        if not ok:
            print("EXPECT", dumps(expected)[:350], "GOT", dumps(actual)[:350])

    def finish(self):
        self.stream.close()
        with (self.out/"results.md").open("x", encoding="utf8") as report:
            print("# 新豆瓣 · 逐条实测\n", self.env, "\n", file=report)
            print("前置条件在每组开头给出，组内依次累积。操作含脱敏输入和响应，见对应 JSONL 实际行。C 单列。统计值的键 n、sum、avg、display、bins 对应人数、星数、均分、展示与一至五星。均分用 Decimal 比较数值，尾零保留在原始记录中。\n", file=report)
            last = None
            for i, r in enumerate(self.rows, 1):
                if r["pre"] != last:
                    last = r["pre"]
                    print(f'\n## {r["requirement"]} · {last}\n\n|编号|操作|预期|实际|判定|证据行|\n|---|---|---|---|---|---|', file=report)
                print(f'|{r["case"]}|{r["operation"]}|\x60{dumps(r["expected"])}\x60|\x60{dumps(r["actual"])}\x60|{r["result"]}|[L{i}](cases.jsonl#L{i})|', file=report)
        for group in [*GROUPS, "T1–T7"]:
            subset = [r for r in self.rows if (r["case"].split("-")[0] == group if group != "T1–T7" else not r["case"].startswith("C-"))]
            print(group, len(subset), dict(Counter(r["result"] for r in subset)))
        return all(r["result"]=="PASS" for r in self.rows)


log = Evidence()
clients = {}
origin = None


@contextmanager
def service():
    global origin
    os.environ["NEWDOUBAN_PROFILE"] = PROFILE
    from app.main import create_app
    app = create_app(profile=PROFILE)
    # Log only exception types. Request bodies and connection credentials stay private.
    for error_type in (psycopg.Error, Exception):
        original = app.exception_handlers[error_type]
        async def diagnosed(request, exc, handler=original):
            print("HTTP INTERNAL",type(exc).__name__,getattr(exc,"sqlstate",None),flush=True)
            return await handler(request,exc)
        app.exception_handlers[error_type]=diagnosed
    assert app.state.profile == PROFILE
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        origin = "http://127.0.0.1:" + str(sock.getsockname()[1])
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        worker = Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
        worker.start()
        deadline = monotonic()+10
        try:
            while not server.started:
                if monotonic()>deadline:
                    raise TimeoutError("uvicorn")
                sleep(.03)
            print("HTTP", origin, app.state.profile)
            yield
        finally:
            server.should_exit = True
            worker.join(10)
            assert not worker.is_alive()
            print("HTTP stopped")


def api(user, method, path, body=None, status=None, code=None):
    if status is None:
        status = 201 if method == "POST" else 200
    if user not in clients:
        clients[user] = build_opener(ProxyHandler({}), HTTPCookieProcessor())
    data = None if body is None else dumps(body).encode()
    request = Request(origin+"/api"+path, method=method, data=data,
                      headers={"Content-Type":"application/json","Origin":origin})
    try:
        response = clients[user].open(request, timeout=30)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read()
        payload = json.loads(raw) if raw else {}
        error = payload.get("error", {}).get("code")
        safe = None if body is None else {k:v for k,v in body.items() if k!="password"}
        log.action(user=NAMES[user], method=method, path="/api"+path, body=safe,
                   expected_http=[status,code], actual_http=[response.status,error], response=payload)
        if (status,code) != (response.status,error) or (status==204 and raw):
            log.verify(f"{method} {path}", [status,code], [response.status,error, len(raw)])
            raise RuntimeError("HTTP mismatch")
        return payload


def standard(group, pre, users=(1,2)):
    log.group(group, "恢复 P06 夹具，"+pre)
    clients.clear()
    from tests.acceptance.setup import restore
    restore()
    for u in users:
        name = NAMES[u]
        data = api(u,"POST","/sessions",dict(username=name,password=password_for(PROFILE,name)))
        assert data["account"]["user_id"]==u
