"""Run after python -B -X utf8 -m tests.fixtures reset p08."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from json import dumps
from secrets import token_urlsafe

from fastapi import Request
from fastapi.testclient import TestClient

from app.auth import require_user, router
from app.db import transaction
from app.main import create_app
from app.passwords import verify_password
from app.settings import connect
from tests.fixtures import check, password_for


app = create_app(router, profile="p08")
USERS = "/api/users"
LOGIN = "/api/sessions"
LOGOUT = "/api/sessions/current"
ME = "/api/me"
PROBE = "/test-only/identity"
ORIGIN = "http://testserver"


@app.post(PROBE)
def protected_operation(request: Request):
    # Test-only caller. No extra routes are added to the exported router.
    with transaction(request, write=True) as db:
        account = require_user(request)
        assert request.state.db is db and db.info.dbname == "douban_p08"
        return account["user_id"]


def expect_error(response, status, code):
    assert response.status_code == status, (response.status_code, status)
    assert "set-cookie" not in response.headers
    data = response.json()
    assert set(data) == {"error"} and set(data["error"]) == {"code", "message", "field"}
    assert data["error"]["code"] == code
    return data["error"]


def instant(value):
    dt = datetime.fromisoformat(value)
    assert dt.utcoffset() == timedelta(0)
    return dt


def assert_account(account, name, nickname):
    assert set(account) == {"user_id", "username", "nickname", "registered_at"}
    assert account["user_id"] > 0 and (account["username"], account["nickname"]) == (name, nickname)
    instant(account["registered_at"])


def count_rows(db):
    return db.execute("SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM auth_sessions)").fetchone()


def test_inputs(db):
    with TestClient(app) as client:
        data = dict(username="new", password=token_urlsafe(), nickname="新")
        invalid = [[], None, {}, *[{k: v for k, v in data.items() if k != field} for field in data],
                   dict(data, user_id=2), dict(data, password=1), dict(data, password=""),
                   dict(data, username="　 "), dict(data, nickname="\t"), dict(data, username="x\x00"),
                   dict(data, nickname=False)]
        for body in invalid:
            expect_error(client.post(USERS, json=body), 422, "INVALID_INPUT")
        duplicate = '{"username":"new",' + dumps(data)[1:]
        for raw in [duplicate, "{", b"\xff"]:
            expect_error(client.post(USERS, content=raw, headers={"content-type": "application/json"}),
                         422, "INVALID_INPUT")
        expect_error(client.post(LOGIN, json=data), 422, "INVALID_INPUT")
        expect_error(client.post(LOGIN, content=dumps(data)), 422, "INVALID_INPUT")
        expect_error(client.get(ME + "?user_id=2"), 422, "INVALID_INPUT")
        expect_error(client.request("DELETE", LOGOUT, json={}), 422, "INVALID_INPUT")
        expect_error(client.get(ME), 401, "AUTH_REQUIRED")
        expect_error(client.post(PROBE), 401, "AUTH_REQUIRED")
        expect_error(client.delete(LOGOUT), 401, "AUTH_REQUIRED")
        for headers in [
            {"Origin": "null"}, {"Origin": "https://testserver"}, {"Origin": ORIGIN + ":8000"},
            {"Origin": "http://elsewhere.invalid"}, {"Origin": ORIGIN + "/path"},
            {"Referer": "http://elsewhere.invalid/path"}, {"Sec-Fetch-Site": "same-site"},
            {"Sec-Fetch-Site": "cross-site", "Origin": ORIGIN}, {"Sec-Fetch-Mode": "cors"},
            [("Origin", ORIGIN), ("Origin", ORIGIN)],
        ]:
            expect_error(client.post(USERS, json=data, headers=headers), 403, "FORBIDDEN")
        expect_error(client.post(LOGIN, json={}, headers={"Origin": "null"}), 403, "FORBIDDEN")
        assert count_rows(db) == (3, 0)
        print("T2-01 PASS invalid input 422, guest 401, browser origin rejection 403; users=3 sessions=0")


def test_registration(db):
    password = " " + token_urlsafe() + " "
    data = dict(username="　Cafe\u0301 ", password=password, nickname="  新人　")
    with TestClient(app, headers={"Origin": ORIGIN + ":80", "Sec-Fetch-Site": "same-origin"}) as client:
        registered = client.post(USERS, json=data)
        assert registered.status_code == 201 and "set-cookie" not in registered.headers
        first = registered.json()
        assert_account(first, "Café", "新人")
        expect_error(client.get(ME), 401, "AUTH_REQUIRED")
        duplicate = dict(username="Café", password=token_urlsafe(), nickname="另一个昵称")
        error = expect_error(client.post(USERS, json=duplicate), 409, "USERNAME_TAKEN")
        assert error["field"] == "username"
        expect_error(client.post(USERS, json=dict(data, username="CAFÉ")), 409, "USERNAME_TAKEN")
        second = client.post(USERS, json=dict(data, username="autre"))
        assert second.status_code == 201
        assert_account(second.json(), "autre", "新人")
        assert second.json()["user_id"] != first["user_id"]
        rows = db.execute(
            "SELECT username, nickname, registered_at, password_hash FROM users WHERE user_id > 3 ORDER BY user_id"
        ).fetchall()
        assert len(rows) == 2 and rows[0][:3] == ("Café", "新人", instant(first["registered_at"]))
        assert all(row[3] != password and verify_password(password, row[3]) for row in rows)
        assert rows[0][3] != rows[1][3]
        print("T2-02/T5 PASS 201/409/201, NFC, trim, case-insensitive, nickname, UTC, independent salts")
        errors = []
        for name, supplied in [("Café", password.strip()), ("missing", password)]:
            response = client.post(LOGIN, json={"username": name, "password": supplied})
            errors.append(expect_error(response, 401, "BAD_CREDENTIALS"))
            assert supplied not in response.text
        assert errors[0] == errors[1] and count_rows(db) == (5, 0)
        valid = client.post(LOGIN, json=dict(username="cafÉ", password=password))
        assert valid.status_code == 201 and valid.json()["account"] == first
        assert client.get(ME).json() == first and client.delete(LOGOUT).status_code == 204
        print("T2-03 PASS wrong and unknown 401 BAD_CREDENTIALS, exact password 201, me 200, logout 204")

    def register_once(_):
        with TestClient(app) as client:
            return client.post(USERS, json=dict(data, username="parallel" if _ else "PARALLEL")).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = sorted(pool.map(register_once, range(2)))
    assert results == [201, 409] and count_rows(db) == (6, 0)
    print("T2-04/T5 PASS parallel registration", results, "one account persisted")


def sign_in(client, db, name, nickname, uid):
    password = password_for("p08", name)
    response = client.post(LOGIN, json=dict(username=name, password=password))
    assert response.status_code == 201 and set(response.json()) == {"account", "expires_at"}
    account = response.json()["account"]
    assert_account(account, name, nickname)
    assert account["user_id"] == uid
    cookie = response.headers["set-cookie"].lower()
    assert all(x in cookie for x in ("httponly", "samesite=strict", "path=/"))
    assert all(x not in cookie for x in ("domain=", "max-age=", "expires="))
    sid = client.cookies["sid"]
    assert sid not in response.text and password not in response.text
    digest = sha256(sid.encode("ascii")).digest()
    who, expires, lifetime = db.execute(
        "SELECT user_id, expires_at, expires_at-created_at FROM auth_sessions WHERE token_hash=%s",
        (digest,),
    ).fetchone()
    assert who == uid and expires == instant(response.json()["expires_at"])
    assert abs(lifetime - timedelta(days=1)) < timedelta(seconds=1)
    me = client.get(ME)
    assert me.status_code == 200 and me.json() == account and me.headers["cache-control"] == "no-store"
    assert client.post(PROBE).json() == uid
    return digest


def test_sessions(db):
    with (TestClient(app, headers={"Origin": ORIGIN}) as first,
          TestClient(app, headers={"Referer": ORIGIN + "/page"}) as other,
          TestClient(app, base_url="https://testserver") as yi):
        a = sign_in(first, db, "jia", "甲", 1)
        b = sign_in(other, db, "jia", "甲", 1)
        c = sign_in(yi, db, "yi", "乙", 2)
        assert len({a, b, c}) == 3 and count_rows(db) == (6, 3)
        assert all(cookie.secure for cookie in yi.cookies.jar)
        print("T2-05 PASS independent sessions 1/1/2, 24h, DB digest match, host-only Strict HttpOnly /, HTTPS Secure")
        for method, path in [("DELETE", LOGOUT), ("POST", PROBE)]:
            expect_error(first.request(method, path, headers={"Origin": "http://elsewhere.invalid"}),
                         403, "FORBIDDEN")
        assert count_rows(db) == (6, 3)
        original = first.cookies["sid"]
        logout = first.delete(LOGOUT)
        assert logout.status_code == 204 and not logout.content
        assert "max-age=0" in logout.headers["set-cookie"].lower() and "sid" not in first.cookies
        expect_error(first.post(PROBE), 401, "AUTH_REQUIRED")
        first.cookies.set("sid", original)
        expect_error(first.get(ME), 401, "AUTH_REQUIRED")
        expect_error(first.post(PROBE), 401, "AUTH_REQUIRED")
        expect_error(first.delete(LOGOUT), 401, "AUTH_REQUIRED")
        assert other.post(PROBE).json() == 1 and yi.post(PROBE).json() == 2
        assert count_rows(db) == (6, 2)
        print("T2-06 PASS cross-origin 403, logout 204, missing/revoked 401, other sessions 1/2 valid")
        # fixed_session protects created_at, so insert a separate expired fixture.
        assert other.delete(LOGOUT).status_code == 204
        expired = token_urlsafe(32)
        with connect("p08", "owner") as owner:
            assert owner.execute(
                """INSERT INTO auth_sessions(token_hash, user_id, created_at, expires_at)
                   VALUES (%s, 1, now() - interval '2 days', now() - interval '1 day')""",
                (sha256(expired.encode("ascii")).digest(),),
            ).rowcount == 1
        other.cookies.set("sid", expired)
        expect_error(other.get(ME), 401, "AUTH_REQUIRED")
        expect_error(other.post(PROBE), 401, "AUTH_REQUIRED")
        expect_error(other.delete(LOGOUT), 401, "AUTH_REQUIRED")
        assert yi.post(PROBE).json() == 2 and yi.delete(LOGOUT).status_code == 204
        assert db.execute("SELECT count(*) FROM auth_sessions WHERE expires_at > now()").fetchone() == (0,)
        print("T2-07 PASS expired me/write/logout 401, yi still valid, then logout 204; active sessions=0")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    check("p08")
    with connect("p08") as db:
        test_inputs(db)
        test_registration(db)
        test_sessions(db)
    print("PASS P08 T2-01..07 including T5 username checks")
