"""Run with python -B -X utf8 -m tests.m2_check. Owns only the m2 fixture."""
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
import os
import secrets
import socket
from threading import Thread
import time

import httpx
import uvicorn

from app.settings import connect
from tests.fixtures import reset, check, password_for


@contextmanager
def server():
    # Use the very same entry point as the README, bound to the isolated database.
    os.environ["NEWDOUBAN_PROFILE"] = "m2"
    from app.main import app

    assert app.state.profile == "m2"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        service = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
        worker = Thread(target=service.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 15
            while not service.started:
                assert worker.is_alive() and time.monotonic() < deadline
                time.sleep(.02)
            print("Uvicorn app.main:app / douban_m2 / port", port)
            yield f"http://127.0.0.1:{port}"
        finally:
            service.should_exit = True
            worker.join(10)
            assert not worker.is_alive()
            print("HTTP server stopped")


def call(client, method, path, status=200, code=None, **kwargs):
    response = client.request(method, path, **kwargs)
    print(method, path, response.status_code, flush=True)
    assert response.status_code == status, (method, path, "expected", status)
    if status == 204:
        assert not response.content
        return None
    data = response.json()
    if code:
        assert set(data) == {"error"}
        assert set(data["error"]) == {"code", "message", "field"}
        assert data["error"]["code"] == code
        print("  error", code)
    return data


def browse(client, stage):
    page = call(client, "GET", "/api/works")
    assert (page["total"], page["limit"], page["offset"]) == (2, 20, 0)
    assert [c["work_id"] for c in page["items"]] == [1, 2]
    keyword = call(client, "GET", "/api/works?q=x")
    by_tag = call(client, "GET", "/api/works?tag_id=1")
    empty = call(client, "GET", "/api/works?q=y&tag_id=1")
    assert keyword == by_tag == {**page, "items": page["items"][:1], "total": 1}
    assert empty == {**page, "items": [], "total": 0}
    result = call(client, "GET", "/api/works?q=x&tag_id=1&tag_id=2&tag_id=2&limit=1")
    assert result["items"] == page["items"][:1] and result["total"] == 1
    tags = call(client, "GET", "/api/tags")
    assert {t["tag_id"] for t in tags["items"]} == {1, 2}
    x = call(client, "GET", "/api/works/1")
    y = call(client, "GET", "/api/works/2")
    assert [x["work_id"], y["work_id"]] == [1, 2]
    for detail in (x, y):
        assert set(detail) == set(("work_id title year summary site subject_id version_no "
                                   "releases directors tags sources stats reviews").split())
        assert detail["releases"] and detail["directors"] and detail["summary"]
        assert detail["sources"][0]["version_no"] == detail["version_no"] == 1
        ref = detail["sources"][0]["reference_rating"]
        assert tuple(Decimal(str(ref[k])) for k in ("value","worst","best")) == (Decimal("7.5"), 2, 10)
        assert set(detail["stats"]) == set(("work_id rating_count star_sum avg_stars display_stars "
                                           "star_1 star_2 star_3 star_4 star_5").split())
    assert len(x["tags"]) == 2 and len(x["reviews"]) == 3
    assert {r["review_id"] for r in x["reviews"]} == {1, 2, 3}
    assert [len(s["comments"]) for s in x["sources"]] == [5]
    assert all(set(c) == {"source_id", "body"} for c in x["sources"][0]["comments"])
    assert x["stats"]["rating_count"] == 0
    assert x["stats"]["display_stars"] is None and x["stats"]["avg_stars"] is None
    assert y["stats"]["rating_count"] == 2 and y["stats"]["display_stars"] == "4.0"
    assert Decimal(y["stats"]["avg_stars"]) == 4
    assert [y["stats"][f"star_{n}"] for n in range(1, 6)] == [0, 0, 1, 0, 1]
    print("PASS", stage, "2 works, filter X once, X 2 tags/3 site reviews/5 examples/0 votes, Y 2 votes/4.0")
    return page, keyword, by_tag, empty, result, tags, x, y


def login(client, credentials, uid):
    result = call(client, "POST", "/api/sessions", 201, json=credentials)
    assert set(result) == {"account", "expires_at"}
    account = result["account"]
    assert set(account) == {"user_id", "username", "nickname", "registered_at"}
    assert account["user_id"] == uid and account["username"] == credentials["username"]
    assert datetime.fromisoformat(result["expires_at"]) > datetime.fromisoformat(account["registered_at"])
    assert client.cookies.get("sid")
    assert call(client, "GET", "/api/me") == account
    return account


def verify(origin):
    def client():
        return httpx.Client(base_url=origin, headers={"Origin": origin}, timeout=10, trust_env=False)

    def sessions(expected):
        with connect("m2") as db:
            rows = db.execute("SELECT user_id, count(*) FROM auth_sessions GROUP BY user_id ORDER BY user_id").fetchall()
            assert rows == expected
            print("PASS committed session counts", rows)

    with client() as one, client() as two, client() as other:
        assert call(one, "GET", "/health")["status"] == "ok"
        guest = browse(one, "guest")
        call(one, "GET", "/api/me", 401, "AUTH_REQUIRED")
        credentials = {"username": "m2-user", "password": secrets.token_urlsafe(24)}
        body = {**credentials, "nickname": "联调"}
        account = call(one, "POST", "/api/users", 201, json=body)
        assert set(account) == {"user_id", "username", "nickname", "registered_at"}
        assert account["nickname"] == "联调" and not one.cookies.get("sid")
        uid = account["user_id"]
        call(one, "POST", "/api/users", 409, "USERNAME_TAKEN", json=body)
        call(one, "GET", "/api/me", 401, "AUTH_REQUIRED")
        sessions([])
        assert login(one, credentials, uid) == account
        assert browse(one, "authenticated") == guest
        assert login(two, credentials, uid) == account
        jia = login(other, {"username":"jia","password":password_for("m2","jia")}, 1)
        assert jia["nickname"] == "甲"
        sessions([(1, 1), (uid, 2)])
        call(one, "DELETE", "/api/sessions/current", 403, "FORBIDDEN",
             headers={"Origin":"https://example.invalid"})
        assert call(one, "GET", "/api/me") == account
        call(one, "DELETE", "/api/sessions/current", 204)
        assert not one.cookies.get("sid")
        call(one, "GET", "/api/me", 401, "AUTH_REQUIRED")
        call(one, "DELETE", "/api/sessions/current", 401, "AUTH_REQUIRED")
        assert browse(one, "logged out") == guest
        assert call(two, "GET", "/api/me") == account
        assert call(other, "GET", "/api/me") == jia
        sessions([(1, 1), (uid, 1)])
        print("PASS public responses identical, second session and other account independent")
        call(two, "DELETE", "/api/sessions/current", 204)
        call(other, "DELETE", "/api/sessions/current", 204)
        sessions([])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    reset("m2")
    check("m2")
    try:
        with server() as origin:
            verify(origin)
    finally:
        reset("m2")
        check("m2")
    print("PASS M2")
