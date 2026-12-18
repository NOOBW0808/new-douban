"""M3: run python -B -X utf8 -m tests.m3_check. Only resets douban_m3."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from hashlib import sha256
import os
from pathlib import Path
import re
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
    os.environ["NEWDOUBAN_PROFILE"] = "m3"
    from app.main import app

    assert app.state.profile == "m3"
    contract = Path("docs/api.md").read_text("utf8").split("## 3.")[0]
    expected = set(re.findall(r"`(GET|POST|DELETE|PUT|PATCH) (/api/[^`?]+)", contract))
    mounted = {(method.upper(), path) for path, row in app.openapi()["paths"].items() for method in row}
    assert len(expected) == 33 and mounted == expected | {("GET", "/health")}, mounted ^ expected
    print("PASS 33 API methods and health mounted, profile m3")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        service = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
        worker = Thread(target=service.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 15
            while not service.started:
                assert worker.is_alive() and time.monotonic() < deadline
                time.sleep(.02)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}", expected
        finally:
            service.should_exit = True
            worker.join(10)
            assert not worker.is_alive()
            print("Uvicorn stopped")


counts = Counter()
successes = set()


class Actor:
    def __init__(self, client, name):
        self.client = client
        self.name = name

    def __call__(self, method, path, status=200, code=None, **kwargs):
        response = self.client.request(method, "/api" + path, **kwargs)
        counts[response.status_code] += 1
        print(self.name, method, path, "expected", status, "got", response.status_code, code or "")
        assert response.status_code == status
        if status < 300:
            successes.add((method, "/api" + path.split("?")[0]))
        if status == 204:
            assert response.content == b""
            return None
        data = response.json()
        if code:
            assert data["error"]["code"] == code, data["error"]["code"]
        return data

    def get(self, path, **kwargs):
        return self("GET", path, **kwargs)

    def rate(self, stars):
        return self("POST", RATINGS, 201, json={"stars": stars})["rating"]

    def review(self, body):
        return self("POST", "/works/1/reviews", 201, json={"body": body})

    def feed(self):
        return self.get("/me/feed")["items"]


@contextmanager
def scenario(origin, label):
    print("\nCASE", label, flush=True)
    reset("m3")
    with ExitStack() as stack:
        actors = []
        for uid, name in enumerate(("jia", "yi", "bing"), 1):
            client = stack.enter_context(httpx.Client(base_url=origin, headers={"Origin": origin},
                                                    timeout=15, trust_env=False))
            actor = Actor(client, name)
            result = actor("POST", "/sessions", 201, json={
                "username": name, "password": password_for("m3", name)})
            assert result["account"]["user_id"] == uid
            actors.append(actor)
        yield actors
    print("PASS", label)


RATINGS = "/works/1/ratings"
FOLLOW = "/me/following/2"
RECORDS = "/me/records"


def sql(query, params=()):
    # Separate connection, after the HTTP response, with no reference to the stats view.
    with connect("m3") as db:
        return db.execute(query, params).fetchall()


def independent(rows, work_id):
    stars = [s for _, s in rows]
    distribution = {f"star_{n}": stars.count(n) for n in range(1, 6)}
    assert sum(distribution.values()) == len(stars)
    assert sum(n * distribution[f"star_{n}"] for n in range(1, 6)) == sum(stars)
    return dict(work_id=work_id, star_sum=sum(stars), rating_count=len(stars), **distribution)


def audit(actors, label, expected, *, reviews=3, follow=True):
    a, b, _ = actors
    rows = sql("SELECT user_id,stars FROM ratings WHERE work_id=1 ORDER BY user_id")
    print("AUDIT", label, "hand", expected, "committed", rows)
    assert rows == expected
    assert sql("SELECT user_id,stars FROM ratings WHERE work_id=2 ORDER BY user_id") == [(1, 5), (2, 3)]
    ranking = a.get("/rankings")
    mean = Fraction(sum(s for _, s in rows)) / len(rows) if rows else None
    if mean is None:
        order = [(2, 1)]
    elif mean > 4 or (mean == 4 and len(rows) >= 2):
        order = [(1, 1), (2, 1 if mean == 4 and len(rows) == 2 else 2)]
    else:
        order = [(2, 1), (1, 2)]
    ranks = [(item["work"]["work_id"], item["rank_no"]) for item in ranking["items"]]
    assert ranks == order and ranking["total"] == len(order), ranks
    for wid, votes in ((1, rows), (2, [(1, 5), (2, 3)])):
        detail = a.get(f"/works/{wid}")
        stats = a.get(f"/works/{wid}/stats")
        calculated = independent(votes, wid)
        print("computed", calculated, "detail", detail["stats"], "stats", stats, "ranks", ranks)
        assert detail["stats"] == stats
        assert {k: stats[k] for k in calculated} == calculated
        if wid == 1:
            assert len(detail["tags"]) == 2 and len(detail["reviews"]) == reviews
            assert detail["sources"][0]["reference_rating"]["value"] == 7.5
            assert len(detail["sources"][0]["comments"]) == 5
        if votes:
            # Compare at the database's numeric scale, independently round the display.
            average = Decimal(calculated["star_sum"]) / len(votes)
            raw = Decimal(stats["avg_stars"])
            assert abs(average - raw) < Decimal("1e-15")
            assert str(average.quantize(Decimal("0.1"), ROUND_HALF_UP)) == stats["display_stars"]
            item = next(item for item in ranking["items"] if item["work"]["work_id"] == wid)
            assert item["stats"] == stats and all(item["work"][k] == detail[k] for k in ("title","year"))
        else:
            assert stats["avg_stars"] is stats["display_stars"] is None
    personal = []
    for uid, actor in enumerate(actors, 1):
        ratings = actor.get(RECORDS)["ratings"]
        assert all(r["user_id"] == uid for r in ratings)
        personal.extend((uid, r["stars"]) for r in ratings if r["work_id"] == 1)
    feed = [(e["user_id"], e["work_id"], e["kind"], e.get("stars")) for e in a.feed() if e["kind"] == "rating" and e["work_id"] == 1]
    print("personal X", personal, "jia feed", feed, "exact mean", mean)
    assert personal == expected
    assert feed == [(2, 1, "rating", s) for uid, s in rows if uid == 2 and follow]
    print("PASS", label, "SQL / detail / stats / rank / personal / feed", flush=True)


def t6(origin):
    with scenario(origin, "T6 six checkpoints") as actors:
        a, b, _ = actors
        a("POST", FOLLOW, 201)
        audit(actors, "0", [])
        first = a.rate(5)["publication_seq"]
        audit(actors, "1", [(1, 5)])
        a("POST", RATINGS, 409, "RATING_EXISTS", json={"stars": 1})
        audit(actors, "1 duplicate", [(1, 5)])
        second = b.rate(3)["publication_seq"]
        audit(actors, "2", [(1, 5), (2, 3)])
        changed = a("PATCH", f"{RATINGS}/{first}", json={"stars": 1})
        assert changed["old_stars"] == 5 and changed["rating"]["publication_seq"] == first
        audit(actors, "3", [(1, 1), (2, 3)])
        b("DELETE", f"{RATINGS}/{second}")
        audit(actors, "4", [(1, 1)])
        a("DELETE", f"{RATINGS}/{first}")
        audit(actors, "5", [])
        assert a.get("/works/1")["stats"]["rating_count"] == 0
        assert not sql("SELECT 1 FROM rating_history")
    with scenario(origin, "T6 same stars and extra review") as actors:
        a, b, _ = actors
        a.rate(4)
        b.rate(4)
        audit(actors, "4+4", [(1, 4), (2, 4)], follow=False)
        a.review("第四条")
        audit(actors, "4+4 extra review", [(1, 4), (2, 4)], reviews=4, follow=False)
    with scenario(origin, "T6 denied writes") as actors:
        a, b, _ = actors
        first = a.rate(5)["publication_seq"]
        a("POST", RATINGS, 409, "RATING_EXISTS", json={"stars": 1})
        b("PATCH", f"{RATINGS}/{first}", 403, "FORBIDDEN", json={"stars": 1})
        b("DELETE", f"{RATINGS}/{first}", 403, "FORBIDDEN")
        a("PATCH", f"{RATINGS}/{first}", 422, "INVALID_INPUT", json={"stars": 3.5})
        audit(actors, "unchanged", [(1, 5)], follow=False)
        assert not sql("SELECT 1 FROM rating_history")
    with scenario(origin, "T6 11/3") as actors:
        for actor, value in zip(actors, (5, 5, 1)):
            actor.rate(value)
        audit(actors, "11/3", [(1, 5), (2, 5), (3, 1)], follow=False)


PREVIOUS = [("rating",2,3),("review",3,"乙评 X 一"),("review",4,"乙评 X 二")]


def verify_feed(reader, events, *, active=True):
    if active:
        events = PREVIOUS + events
    feed = reader.feed()
    actual = [(e["kind"], e["publication_seq"], e.get("stars", e.get("body"))) for e in feed]
    print("feed", reader.name, actual)
    assert actual == events and all(e["user_id"] == 2 for e in feed)
    return feed


def community(origin):
    with scenario(origin, "T7 joined workflows") as (a, b, _):
        assert a("POST", FOLLOW, 201) == {"followed_id": 2, "following": True}
        assert a.get("/me/following")["items"] == [{"user_id": 2, "nickname": "乙"}]
        assert b.get("/me/followers")["items"] == [{"user_id": 1, "nickname": "甲"}]
        assert not b.get("/me/following")["items"]
        verify_feed(a, [])
        a("POST", FOLLOW, 409, "FOLLOW_EXISTS")
        a("POST", "/me/following/1", 422, "SELF_FOLLOW")
        status = b("PUT", "/works/1/status", json={"status": "想看"})
        first = b.rate(5)["publication_seq"]
        comment = b.review("第一版")
        seq = comment["publication_seq"]
        rid = comment["review_id"]
        path = f"/reviews/{rid}"
        like = path + "/likes"
        verify_feed(a, [("rating", first, 5), ("review", seq, "第一版")])
        a("DELETE", path, 403, "FORBIDDEN")
        b("POST", like, 403, "FORBIDDEN")
        observed = [a.get(like)["like_count"]]
        observed.append(a("POST", like, 201)["like_count"])
        a("POST", like, 409, "LIKE_EXISTS")
        observed.append(a.get(like)["like_count"])
        observed.append(a("DELETE", like + "/me")["like_count"])
        print("likes", observed)
        assert observed == [0, 1, 1, 0]
        a("POST", like, 201)

        playlist = a("POST", "/playlists", 201, json={"name": "周末", "description": "两部"})
        listing = "/playlists/" + str(playlist["playlist_id"])
        for wid, note in ((1, "推荐 X"), (2, "推荐 Y")):
            a("POST", listing + "/items", 201, json={"work_id": wid, "recommendation": note})
        prior_note = next(i["recommendation"] for i in b.get(listing)["items"] if i["work_id"] == 1)
        assert a("PATCH", listing, 200, json={"description":" "})["description"] == ""
        assert a("PATCH", listing + "/items/1", 200, json={"recommendation":""})["recommendation"] == ""
        a("PATCH", listing + "/items/1", 200, json={"recommendation":prior_note})
        a("PATCH", listing, 200, json={"description":playlist["description"]})
        a("POST", listing + "/items", 409, "ITEM_EXISTS", json={"work_id": 1, "recommendation": "改写"})
        b("DELETE", listing, 403, "FORBIDDEN")
        assert playlist in b.get("/users/1/playlists")["items"]
        assert [(i["work_id"], i["recommendation"]) for i in b.get(listing)["items"]] == [
            (1, "推荐 X"), (2, "推荐 Y")]
        assert playlist in a.get(RECORDS)["playlists"] and playlist not in b.get(RECORDS)["playlists"]

        def inspect(stars, review):
            detail = a.get("/works/1")
            ranking = a.get("/rankings")["items"]
            position = next(item for item in ranking if item["work"]["work_id"] == 1)
            assert position["rank_no"] == (1 if stars > 4 else 2)
            assert position["stats"] == detail["stats"] == a.get("/works/1/stats")
            assert detail["stats"]["rating_count"] == 1 and detail["stats"]["star_sum"] == stars
            records = b.get(RECORDS)
            assert status in records["statuses"]
            assert [(r["publication_seq"], r["stars"]) for r in records["ratings"]
                    if r["work_id"] == 1] == [(first, stars)]
            matches = [r for r in records["reviews"] if r["review_id"] == rid]
            assert matches == [r for r in detail["reviews"] if r["review_id"] == rid]
            expected = [("rating", first, stars)]
            if review:
                assert len(matches) == 1 and (matches[0]["body"], matches[0]["like_count"]) == (review, 1)
                assert a.get(like)["like_count"] == 1
                expected.append(("review", seq, review))
            else:
                assert not matches and len(detail["reviews"]) == 3
                a("GET", like, 404, "NOT_FOUND")
                assert not sql("SELECT 1 FROM review_likes WHERE review_id=%s", (rid,))
                assert not sql("SELECT 1 FROM review_history WHERE publication_seq=%s", (seq,))
            verify_feed(a, expected)
            print("PASS integrated X", stars, "rank", position["rank_no"], "review", review, "likes", len(matches))

        inspect(5, "第一版")
        b("PATCH", f"{RATINGS}/{first}", json={"stars": 2})
        b("PATCH", path, json={"body": "第二版"})
        inspect(2, "第二版")
        b("DELETE", path, 204)
        inspect(2, None)
        a("DELETE", listing + "/items/1", 204)
        assert [i["work_id"] for i in b.get(listing)["items"]] == [2]
        a("DELETE", listing, 204)
        assert playlist not in a.get(RECORDS)["playlists"]
        assert a.get("/playlists/1")["items"][0]["recommendation"] == "甲推荐 Y"
        assert a.get("/works")["total"] == 2
        a("DELETE", FOLLOW)
        b.review("取关之后")
        verify_feed(a, [], active=False)
        assert not a.get("/me/following")["items"] and not b.get("/me/followers")["items"]


def history(origin):
    with scenario(origin, "D07 two readers, edit, gap, page, deletion and repost") as (a, b, c):
        for actor in (a, c):
            actor("POST", FOLLOW, 201)
        first = b.rate(5)["publication_seq"]
        review = b.review("初版")
        seq = review["publication_seq"]
        path = "/reviews/" + str(review["review_id"])
        stamp = verify_feed(a, [("rating", first, 5), ("review", seq, "初版")])
        a("DELETE", FOLLOW)
        b("PATCH", f"{RATINGS}/{first}", json={"stars": 4})
        b("PATCH", path, json={"body": "中版"})
        c("DELETE", FOLLOW)
        b("PATCH", f"{RATINGS}/{first}", json={"stars": 3})
        b("PATCH", path, json={"body": "现版"})
        gap = b.review("空档")["publication_seq"]
        for reader in (a, c):
            verify_feed(reader, [], active=False)
        for actor in (a, c):
            actor("POST", FOLLOW, 201)
        new = b.review("重关后")["publication_seq"]
        tail = [("review", gap, "空档"), ("review", new, "重关后")]
        for reader in (a, c):
            feed = verify_feed(reader, [("rating", first, 3), ("review", seq, "现版"), *tail])
            assert feed[3]["created_at"] == stamp[3]["created_at"]
            latest = reader.get("/me/feed", params={"limit": 2})
            earlier = reader.get("/me/feed", params={"limit": 5, **latest["next_before"]})
            assert earlier["next_before"] is None and earlier["items"] + latest["items"] == feed
        assert a.get("/works/1/stats")["display_stars"] == "3.0"
        assert next(r["body"] for r in a.get("/works/1")["reviews"] if r["review_id"] == review["review_id"]) == "现版"
        b("DELETE", f"{RATINGS}/{first}")
        b("DELETE", path, 204)
        for actor in (a, c):
            verify_feed(actor, tail)
        a("DELETE", FOLLOW)
        fresh = b.rate(1)["publication_seq"]
        assert fresh > new
        b("DELETE", f"{RATINGS}/{first}", 404, "NOT_FOUND")
        a("POST", FOLLOW, 201)
        verify_feed(a, [*tail, ("rating", fresh, 1)])
        verify_feed(c, [*tail, ("rating", fresh, 1)])
        assert sql("SELECT stars, publication_seq FROM ratings WHERE work_id=1") == [(1, fresh)]


def account_locks(origin):
    # Hold just the target's account lock. Prove each HTTP transaction waits
    # using PostgreSQL's blocking graph, without inferring waits from latency.
    with scenario(origin, "DR-02 account locking") as (a, b, _), ThreadPoolExecutor(1) as pool:
        def blocked(label, operation, *args, **kwargs):
            with connect("m3") as gate, gate.transaction():
                gate.execute("SELECT user_id FROM users WHERE user_id=2 FOR NO KEY UPDATE")
                future = pool.submit(operation, *args, **kwargs)
                deadline = time.monotonic() + 6
                while True:
                    waiting, = gate.execute("""
                        SELECT EXISTS (SELECT 1 FROM pg_stat_activity
                          WHERE datname = current_database() AND usename = current_user
                            AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))""").fetchone()
                    if waiting:
                        break
                    assert not future.done() and time.monotonic() < deadline, label
                    gate.execute("SELECT pg_stat_clear_snapshot()")
                    time.sleep(.03)
            result = future.result(timeout=15)
            print("PASS observed lock on user 2:", label)
            return result

        blocked("follow", a, "POST", FOLLOW, 201)
        seq = blocked("publish", b.rate, 5)["publication_seq"]
        blocked("edit", b, "PATCH", f"{RATINGS}/{seq}", json={"stars": 4})
        blocked("unfollow", a, "DELETE", FOLLOW)
        b("PATCH", f"{RATINGS}/{seq}", json={"stars": 3})
        verify_feed(a, [], active=False)
        blocked("delete", b, "DELETE", f"{RATINGS}/{seq}")
        assert not a.feed()


def identity(origin):
    with scenario(origin, "R2 identity, session revoked on business routes") as (a, b, _):
        assert a.get("/me")["user_id"] == 1
        assert a.get("/tags")["items"]
        original = a.client.cookies["sid"]
        a("DELETE", "/sessions/current", 204)
        a("POST", RATINGS, 401, "AUTH_REQUIRED", json={"stars": 5})
        a.client.cookies.set("sid", original)
        a("POST", RATINGS, 401, "AUTH_REQUIRED", json={"stars": 5})
        a("POST", FOLLOW, 401, "AUTH_REQUIRED")
        a("POST", "/reviews/1/likes", 401, "AUTH_REQUIRED")
        a("GET", RECORDS, 401, "AUTH_REQUIRED")
        expired = secrets.token_urlsafe(32)
        with connect("m3", "owner") as fixtures:
            fixtures.execute("""INSERT INTO auth_sessions(token_hash, user_id, created_at, expires_at)
                                VALUES (%s, 1, now() - interval '2 days', now() - interval '1 day')""",
                             (sha256(expired.encode("ascii")).digest(),))
        a.client.cookies.set("sid", expired)
        print("Expired fixture, all three business modules")
        a("POST", RATINGS, 401, "AUTH_REQUIRED", json={"stars": 5})
        a("POST", "/reviews/1/likes", 401, "AUTH_REQUIRED")
        a("GET", "/me/feed", 401, "AUTH_REQUIRED")
        assert not sql("SELECT 1 FROM ratings WHERE work_id=1")
        assert not sql("SELECT 1 FROM review_likes") and not sql("SELECT 1 FROM follow_periods")
        assert a.get("/works/1") == b.get("/works/1")
        assert b.get("/me")["user_id"] == 2
        a.client.cookies.clear()
        signup = a("POST", "/users", 201, json={"username": "m3", "password": secrets.token_urlsafe(24),
                                                "nickname": "合并测试"})
        assert signup["user_id"] == 4


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    try:
        with server() as (origin, expected):
            print("app.main:app", origin)
            t6(origin)
            community(origin)
            history(origin)
            account_locks(origin)
            identity(origin)
            for method, path in expected:
                pattern = re.sub(r"\{\w+\}", "[0-9]+", path)
                assert any(m == method and re.fullmatch(pattern, p) for m, p in successes), (method, path)
            print("PASS all 33 contracted routes exercised successfully", sorted(counts.items()), sum(counts.values()))
    finally:
        reset("m3")
        check("m3")
    print("PASS M3")
