"""Run after python -B -X utf8 -m tests.fixtures reset p11."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from time import monotonic, sleep

from fastapi.testclient import TestClient
import psycopg

from app.auth import router as auth
from app.db import lock_accounts
from app.main import create_app
from app.settings import connect
from app.social import queries, router
from tests.fixtures import check, password_for


PROFILE = "p11"
APP = create_app(auth, router, profile=PROFILE)
COUNTS = Counter()
ME = "/api/me/"
NAMES = {1: "甲", 2: "乙", 3: "丙"}


def call(client, path, method="GET", status=200, code=None, **kwargs):
    res = client.request(method, ME + path, **kwargs)
    COUNTS[res.status_code] += 1
    assert res.status_code == status, (method, path, res.status_code, status)
    data = res.json()
    if code:
        assert set(data) == {"error"} and set(data["error"]) == {"code", "message", "field"}
        assert data["error"]["code"] == code, data
    else:
        assert res.headers["Cache-Control"] == "no-store"
    return data


def login(client, username, uid):
    r = client.post("/api/sessions", json=dict(username=username, password=password_for(PROFILE, username)))
    assert r.status_code == 201 and r.json()["account"]["user_id"] == uid


def change(client, target, following):
    method, status = ("POST", 201) if following else ("DELETE", 200)
    assert call(client, f"following/{target}", method, status) == dict(followed_id=target, following=following)


def people(client, following, followers):
    for path, ids in (("following", following), ("followers", followers)):
        assert call(client, path) == {"items": [dict(user_id=i, nickname=NAMES[i]) for i in ids]}


def periods(db):
    return db.execute("SELECT * FROM follow_periods ORDER BY start_seq").fetchall()


def feed(client, *values, **params):
    page = call(client, "feed", params=params)
    assert set(page) == {"items", "next_before"}
    rows = page["items"]
    assert [r.get("stars", r.get("body")) for r in rows] == list(values), rows
    for r in rows:
        common = {"kind", "publication_seq", "user_id", "work_id", "created_at", "version_seq", "updated_at"}
        assert set(r) == common | {"rating": {"stars"}, "review": {"body", "review_id"}}[r["kind"]]
        assert r["publication_seq"] <= r["version_seq"]
        assert datetime.fromisoformat(r["created_at"]) <= datetime.fromisoformat(r["updated_at"])
        assert datetime.fromisoformat(r["created_at"]).utcoffset() == timedelta(0)
    assert rows == sorted(rows, key=lambda r: (datetime.fromisoformat(r["created_at"]), r["publication_seq"]))
    print("feed", params, [(r["publication_seq"], r["version_seq"], r.get("stars", r.get("body")))
                           for r in rows], "next", page["next_before"])
    return page


def test_access(a, guest, db):
    for path, method in [("records", "GET"), ("feed", "GET"), ("following", "GET"), ("followers", "GET"),
                         ("following/2", "POST"), ("following/2", "DELETE")]:
        call(guest, path, method, 401, "AUTH_REQUIRED")
        call(a, path + "?user_id=3", method, 422, "INVALID_INPUT")
        call(a, path, method, 422, "INVALID_INPUT", json={"user_id": 3})
    for method in ["POST", "DELETE"]:
        call(a, "following/2", method, 403, "FORBIDDEN", headers={"Origin": "https://other.invalid"})
        call(a, "following/1", method, 422, "SELF_FOLLOW")
        call(a, "following/999", method, 404, "NOT_FOUND")
        for target in ["0", "1.0", "-1", "9223372036854775808"]:
            call(a, "following/" + target, method, 422, "INVALID_INPUT")
    utc = "2026-12-12T10:00:00Z"
    for qs in ["offset=0", "limit=0", "limit=101", "limit=2.5", "limit=2&limit=2",
               "before_seq=12", f"before_at={utc}", "before_at=2026-12-12&before_seq=2",
               "before_at=2026-02-30T00:00:00Z&before_seq=2", "before_at=0&before_seq=2",
               f"before_at={utc}&before_seq=0", f"before_at={utc}&before_seq=9223372036854775808",
               f"before_at={utc}&before_seq=12&before_seq=12"]:
        call(a, "feed?" + qs, "GET", 422, "INVALID_INPUT")
    assert periods(db) == []
    people(a, [], [])
    assert feed(a) == {"items": [], "next_before": None}
    print("T2-08 / T5: six private routes, invalid inputs, cross-origin, self, missing, empty OK")


def test_records(a, b, db):
    assert call(a, "records")["reviews"] == []
    initial = call(b, "records")
    assert initial["statuses"] == initial["playlists"] == []
    with db.transaction():
        lock_accounts(db, 1, 2)
        db.execute("INSERT INTO work_statuses(user_id,work_id,status) VALUES (2,2,'在看')")
        db.execute("INSERT INTO playlists(owner_id,name,description) VALUES (2,'乙单','空片单')")
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (1,1,'甲评')")
        db.execute("INSERT INTO review_likes(user_id,review_id) VALUES (1,1),(3,1)")
    for client, uid, status, stars, name, reviews in [
        (a, 1, "看过", 5, "甲片单", [("甲评", 0)]),
        (b, 2, "在看", 3, "乙单", [("乙评 X 二", 0), ("乙评 X 一", 2)]),
    ]:
        data = call(client, "records")
        assert set(data) == {"ratings", "statuses", "reviews", "playlists"}
        assert [(r["work_id"], r["status"]) for r in data["statuses"]] == [(2, status)]
        assert [(r["work_id"], r["stars"]) for r in data["ratings"]] == [(2, stars)]
        assert [(r["body"], r["like_count"]) for r in data["reviews"]] == reviews
        assert [r["name"] for r in data["playlists"]] == [name]
        assert all(r["nickname"] == NAMES[uid] and r["work_id"] == 1 for r in data["reviews"])
        for group, rows in data.items():
            for row in rows:
                assert row["owner_id" if group == "playlists" else "user_id"] == uid
                fields = {
                    "ratings": "user_id work_id stars publication_seq created_at version_seq updated_at",
                    "reviews": "user_id work_id body publication_seq created_at version_seq updated_at review_id nickname is_demo like_count",
                    "statuses": "user_id work_id status updated_at",
                    "playlists": "owner_id playlist_id name description created_at",
                }
                assert set(row) == set(fields[group].split())
        print("T2-09", uid, status, stars, name, reviews)


def wait_on_target(client, db, following):
    # A real request must wait at the target lock, before changing a period.
    with ThreadPoolExecutor(max_workers=1) as pool, connect(PROFILE) as observer:
        with db.transaction():
            lock_accounts(db, 2)
            future = pool.submit(change, client, 2, following)
            end = monotonic() + 5
            while monotonic() < end:
                if observer.execute("""SELECT 1 FROM pg_stat_activity
                        WHERE datname=current_database() AND %s=ANY(pg_blocking_pids(pid))
                        AND query LIKE '%%FOR NO KEY UPDATE%%'""", (db.info.backend_pid,)).fetchone():
                    break
                sleep(0.02)
            else:
                raise AssertionError("Request did not wait on the target account")
        future.result(timeout=5)
    print("DR-02 observed target user 2 lock wait, following =", following)


def test_direction(a, b, c, db):
    wait_on_target(a, db, True)
    people(a, [2], [])
    people(b, [], [1])
    feed(a, 3, "乙评 X 一", "乙评 X 二")
    original = periods(db)
    call(a, "following/2", "POST", 409, "FOLLOW_EXISTS")
    for target, state, constraint in [(1, "23514", "no_self_follow"), (2, "23505", "one_open_follow")]:
        try:
            with db.transaction():
                lock_accounts(db, target)
                db.execute("INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,%s)", (target,))
        except psycopg.IntegrityError as exc:
            assert (exc.sqlstate, exc.diag.constraint_name) == (state, constraint)
            print("T5 SQL 1 ->", target, exc.sqlstate, exc.diag.constraint_name)
        else:
            raise AssertionError("expected database rejection")
        assert periods(db) == original
    change(b, 1, True)
    change(c, 2, True)
    people(b, [1], [1, 3])
    people(a, [2], [2])
    print("T7c-1 甲关注乙, 乙粉丝甲丙, 乙反向关注甲, duplicate unchanged")


def publish_pair(db, stars, body):
    with db.transaction():
        lock_accounts(db, 2)
        review, = db.execute("""INSERT INTO reviews(user_id,work_id,body)
                                VALUES (2,1,%s) RETURNING review_id""", (body,)).fetchone()
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,%s)", (stars,))
    return review


def edit_pair(db, review, stars, body):
    with db.transaction():
        lock_accounts(db, 2)
        assert db.execute("UPDATE ratings SET stars=%s WHERE user_id=2 AND work_id=1", (stars,)).rowcount == 1
        assert db.execute("UPDATE reviews SET body=%s WHERE review_id=%s", (body, review)).rowcount == 1


def post(db, author, body):
    with db.transaction():
        lock_accounts(db, author)
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (%s,1,%s)", (author, body))


def test_history(a, b, c, db):
    review = publish_pair(db, 2, "首版")
    base = [3, "乙评 X 一", "乙评 X 二"]
    initial = feed(a, *base, "首版", 2)["items"][-2:]
    assert initial[0]["review_id"] == review
    edit_pair(db, review, 5, "甲版")
    first = feed(a, *base, "甲版", 5)["items"][-2:]
    for old, new in zip(initial, first):
        assert old["created_at"] == new["created_at"]
        assert old["publication_seq"] == new["publication_seq"] < new["version_seq"]
    wait_on_target(a, db, False)
    closed = periods(db)
    assert closed[0][4] is not None and closed[0][5] is not None
    change(a, 2, False)
    assert periods(db) == closed
    people(a, [], [2])
    people(b, [1], [3])
    edit_pair(db, review, 4, "丙版")
    feed(a)
    feed(c, *base, "丙版", 4)
    change(c, 2, False)
    edit_pair(db, review, 3, "当前版")
    post(db, 2, "空档")
    feed(a)
    feed(c)
    change(a, 2, True)
    change(c, 2, True)
    assert periods(db)[0] == closed[0]
    people(b, [1], [1, 3])
    post(db, 2, "新评")
    for reader in (a,c):
        feed(reader, *base, "当前版", 3, "空档", "新评")
    current = call(b, "records")
    assert [r["stars"] for r in current["ratings"]] == [3, 3]
    assert [r["body"] for r in current["reviews"]] == ["新评", "空档", "当前版", "乙评 X 二", "乙评 X 一"]
    assert db.execute("SELECT rating_count, star_sum FROM work_rating_stats WHERE work_id=1").fetchone() == (1, 3)
    feed(b, 5, "甲评")
    print("T7c-2 refollow restores current reviews and ratings including gap")
    change(a, 3, True)
    post(db, 3, "丙新评")
    people(a, [2, 3], [2])
    both = [*base, "丙评 X"]
    all_items = feed(a, *both, "当前版", 3, "空档", "新评", "丙新评")["items"]
    assert all_items[-1]["user_id"] == 3
    latest = feed(a, "新评", "丙新评", limit=2)
    cursor = latest["next_before"]
    assert cursor == dict(before_at=all_items[-2]["created_at"], before_seq=all_items[-2]["publication_seq"])
    older = feed(a, *both, "当前版", 3, "空档", limit=7, **cursor)
    assert older["next_before"] is None and older["items"] + latest["items"] == all_items
    # Only the projected clock is made equal here. Exercise the module SQL
    # with actual IDs/periods/history, without modifying triggers or timestamps.
    tied = """WITH ratings AS (
        SELECT user_id, work_id, publication_seq, version_seq, updated_at, stars,
               '2026-12-12 10:00:00.123456Z'::timestamptz AS created_at FROM public.ratings
    ), reviews AS (
        SELECT user_id, work_id, publication_seq, version_seq, updated_at, review_id, body,
               '2026-12-12 10:00:00.123456Z'::timestamptz AS created_at FROM public.reviews
    ) SELECT * FROM (""" + queries.FEED + """) t ORDER BY created_at, publication_seq"""
    args = dict(reader=1, at=None, seq=None, size=6)
    page = db.execute(tied, args).fetchall()
    older = db.execute(tied, dict(args, at=page[0][4], seq=page[0][1])).fetchall()
    assert len(page) == 6 and len(older) == 3
    assert [row[1] for row in older + page] == [r["publication_seq"] for r in all_items]
    assert len({row[4] for row in older + page}) == 1
    print("T7c-3 HTTP 7+2, SQL tied cross-type and cross-author 3+6:", [r[1] for r in older + page])

    with db.transaction():
        lock_accounts(db, 2)
        db.execute("DELETE FROM ratings WHERE user_id=2 AND work_id=1")
        db.execute("DELETE FROM reviews WHERE review_id=%s", (review,))
    assert feed(a, *both, "空档", "新评", "丙新评")["items"][-2:] == latest["items"]
    feed(a, *both, "空档", **cursor)
    feed(c, *base, "空档", "新评")
    assert db.execute("SELECT (SELECT count(*) FROM rating_history), "
                      "(SELECT count(*) FROM review_history)").fetchone() == (0, 0)
    change(c, 2, False)
    new_id = publish_pair(db, 1, "重发")
    change(c, 2, True)
    feed(c, *base, "空档", "新评", "重发", 1)
    new = feed(a, *both, "空档", "新评", "丙新评", "重发", 1)["items"][-2:]
    assert new[0]["review_id"] == new_id != review
    assert new[1]["publication_seq"] > new[0]["publication_seq"] > initial[1]["publication_seq"]
    print("T7c-4 deleted history counts 0/0, old cursor rechecked, repost restored on refollow")


def test_logout(a, b, db):
    original = periods(db)
    # Retain the original session in memory to prove server-side revocation.
    cookie = a.cookies.get("sid")
    assert a.delete("/api/sessions/current").status_code == 204
    a.cookies.set("sid", cookie)
    call(a, "feed?limit=1&before_seq=99&before_at=2026-12-12T10:00:00Z", "GET", 401, "AUTH_REQUIRED")
    call(a, "records", "GET", 401, "AUTH_REQUIRED")
    call(a, "following/2", "DELETE", 401, "AUTH_REQUIRED")
    call(a, "following/2", "POST", 401, "AUTH_REQUIRED")
    assert periods(db) == original
    people(b, [1], [1, 3])
    print("T2-10 revoked session: feed, records, unfollow, follow all 401; periods and 乙 session unchanged")


def run():
    if not __debug__:
        raise SystemExit("Assertions required")
    check(PROFILE)
    with connect(PROFILE) as db, TestClient(APP) as a, TestClient(APP) as b, TestClient(APP) as c:
        assert APP.state.profile == PROFILE and db.info.dbname == "douban_p11"
        print("database", db.info.dbname, db.info.user, db.info.server_version)
        login(a, "jia", 1)
        test_access(a, b, db)
        login(b, "yi", 2)
        login(c, "bing", 3)
        test_records(a, b, db)
        test_direction(a, b, c, db)
        test_history(a, b, c, db)
        test_logout(a, b, db)
    print("PASS P11 social requests", sum(COUNTS.values()), dict(sorted(COUNTS.items())))


if __name__ == "__main__":
    run()
