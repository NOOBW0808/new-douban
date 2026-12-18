"""T4 and rating-related T5. Start with the p09 fixture baseline."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import psycopg
from psycopg.rows import dict_row

from app.settings import connect
from app.db import lock_accounts
from tests.fixtures import check, reset
from . import client, X, VOTES, COMMENTS

STATUS = X + "/status"
TABLES = ("work_statuses", "ratings", "reviews", "rating_history", "review_history",
          "review_likes", "works", "source_ratings", "source_comments", "list_items")
ERRORS = {401: "AUTH_REQUIRED", 403: "FORBIDDEN", 404: "NOT_FOUND",
          409: "RATING_EXISTS", 422: "INVALID_INPUT"}


def state(db):
    # All compared columns are persisted facts. Sequence gaps are allowed.
    return {table: db.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
            for table in TABLES}


def denied(db, actor, method, path, status, **kwargs):
    before = state(db)
    result = actor.request(method, path, **kwargs)
    assert result.status_code == status, (path, status, result.status_code, result.text)
    error = result.json()["error"]
    assert set(error) == {"code", "field", "message"} and error["code"] == ERRORS[status]
    assert state(db) == before
    print(method, path, kwargs, "expected", status, "got", result.status_code,
          error["code"], "unchanged")


def accepted(response, status):
    assert response.status_code == status, (response.status_code, response.text)
    print(response.request.method, response.request.url.path, response.status_code, response.text)
    if status == 204:
        assert not response.content
    else:
        return response.json()


def compare(db, table, row):
    with db.cursor(row_factory=dict_row) as cur:
        saved = cur.execute(f"SELECT * FROM {table} WHERE publication_seq=%s",
                            (row["publication_seq"],)).fetchone()
    for key in ("created_at", "updated_at"):
        saved[key] = saved[key].isoformat()
        row = {**row, key: datetime.fromisoformat(row[key]).isoformat()}
    if table == "reviews":
        saved.update(nickname="甲", is_demo=False, like_count=db.execute(
            "SELECT count(*) FROM review_likes WHERE review_id=%s", (row["review_id"],)
        ).fetchone()[0])
    assert saved == row and row["user_id"] == row["work_id"] == 1


def sql_constraints(db):
    print("T5 SQL")
    for values, code, name in (
        ((1, 2, 4), "23505", "ratings_pkey"),
        ((3, 1, 0), "23514", "ratings_stars_check"),
        ((3, 1, 6), "23514", "ratings_stars_check"),
        ((3, 1, None), "23502", "stars"),
        ((3, 999, 4), "23503", "ratings_work_id_fkey"),
    ):
        before = state(db)
        try:
            with db.transaction():
                lock_accounts(db, values[0])
                db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (%s,%s,%s)", values)
        except psycopg.IntegrityError as exc:
            actual = exc.diag.constraint_name or exc.diag.column_name
            assert (exc.sqlstate, actual) == (code, name)
            print("INSERT", values, exc.sqlstate, actual, "unchanged", state(db) == before)
        else:
            raise AssertionError(values)
        assert state(db) == before


def writes(db, guest, a, b):
    print("T4-A anonymous, provenance, target and body checks")
    for path, method, data in ((STATUS, "PUT", {"status": "在看"}),
                               (COMMENTS, "POST", {"body": "X"}),
                               (VOTES, "POST", {"stars": 4})):
        denied(db, guest, method, path, 401, json=data)
        denied(db, a, method, path, 403, json=data, headers={"Origin": "https://example.invalid"})
        denied(db, a, method, path.replace("/1/", "/999/"), 404, json=data)
        denied(db, a, method, path, 422, json={**data, "user_id": 2})
        denied(db, a, method, path + "?user_id=2", 422, json=data)
    for bad in ("已看", None, 1):
        denied(db, a, "PUT", STATUS, 422, json={"status": bad})
    for bad in ("", "　\n ", "\0", 1, None):
        denied(db, a, "POST", COMMENTS, 422, json={"body": bad})
    for bad in ("0", "1.0", "+1", "9223372036854775808"):
        denied(db, a, "POST", f"/api/works/{bad}/ratings", 422, json={"stars": 1})
    denied(db, a, "POST", VOTES, 422, content='{"stars":1,"stars":2}',
           headers={"Content-Type": "application/json"})

    print("T4-B independent status, vote and comments")
    initial = state(db)
    for value in ("想看", "在看", "看过"):
        result = accepted(a.put(STATUS, json={"status": value}), 200)
        persisted = db.execute("SELECT status,updated_at FROM work_statuses "
                               "WHERE user_id=1 AND work_id=1").fetchall()
        assert persisted == [(value, datetime.fromisoformat(result["updated_at"]))]
        assert result == dict(user_id=1, work_id=1, status=value, updated_at=result["updated_at"])
    assert accepted(a.put(STATUS, json={"status": "看过"}), 200) == result
    assert state(db) == {**initial, "work_statuses": state(db)["work_statuses"]}
    for review_id in (1, 2):
        accepted(b.delete(f"/api/reviews/{review_id}"), 204)
    accepted(b.post(VOTES, json={"stars": 3}), 201)
    assert db.execute("SELECT count(*) FROM reviews WHERE user_id=2").fetchone() == (0,)
    assert db.execute("SELECT count(*) FROM work_statuses WHERE user_id=2").fetchone() == (0,)
    # Bing has only comments in the starting fixture. Publish another without a vote/status.
    with client("bing") as c:
        accepted(c.post(COMMENTS, json={"body": "只写短评"}), 201)
    assert db.execute("SELECT user_id FROM ratings WHERE user_id=3 UNION ALL "
                      "SELECT user_id FROM work_statuses WHERE user_id=3").fetchall() == []
    # Jia now has only the X status. Her first vote does not create a comment.
    rating = accepted(a.post(VOTES, json={"stars": 5}), 201)["rating"]
    assert rating["stars"] == 5
    compare(db, "ratings", rating)
    assert not db.execute("SELECT 1 FROM reviews WHERE user_id=1").fetchone()
    path = f"{VOTES}/{rating['publication_seq']}"
    print("T5 HTTP strict star type, duplicate, identity and publication")
    denied(db, a, "POST", VOTES, 409, json={"stars": 1})
    for data in ({}, *({"stars": v} for v in (0, 6, True, "4", None, 3.5, 4.0))):
        denied(db, a, "POST", VOTES, 422, json=data)
        denied(db, a, "PATCH", path, 422, json=data)
    denied(db, b, "PATCH", path, 403, json={"stars": 1})
    denied(db, b, "DELETE", path, 403)
    denied(db, a, "DELETE", path, 422, json={})
    denied(db, a, "PATCH", path.replace("/1/", "/2/"), 404, json={"stars": 1})
    print("T4-C multiple comments, edit and archives")
    r1, r2 = [accepted(a.post(COMMENTS, json={"body": "  第一段\n第二段　"}), 201)
              for _ in range(2)]
    for row in (r1, r2):
        compare(db, "reviews", row)
        assert row["body"] == "第一段\n第二段"
    assert r1["review_id"] != r2["review_id"]
    original_stats = a.get(X).json()["stats"]
    duplicate = a.post(VOTES, json={"stars": 1})
    assert duplicate.status_code == 409 and "已评" in duplicate.json()["error"]["message"]
    assert a.get(X).json()["stats"] == original_stats
    assert db.execute("SELECT stars FROM ratings WHERE user_id=1 AND work_id=1").fetchone() == (5,)
    print("PASS duplicate vote retained five stars and statistics with two reviews")
    assert r1 in b.get(X).json()["reviews"]
    review = f"/api/reviews/{r1['review_id']}"
    db.execute("INSERT INTO review_likes(user_id,review_id) VALUES (2,%s),(2,%s)",
               (r1["review_id"], r2["review_id"]))
    denied(db, b, "PATCH", review, 403, json={"body": "越权"})
    denied(db, b, "DELETE", review, 403)
    denied(db, a, "PATCH", review, 422, json={"body": "　"})
    before = state(db)
    assert accepted(a.patch(path, json={"stars": 5}), 200)["rating"] == rating
    assert accepted(a.patch(review, json={"body": r1["body"]}), 200) == {**r1, "like_count": 1}
    assert state(db) == before
    changed = accepted(a.patch(path, json={"stars": 1}), 200)
    assert changed["stats"]["rating_count"] == original_stats["rating_count"]
    assert changed["old_stars"] == 5 and changed["rating"]["stars"] == 1
    edited = accepted(a.patch(review, json={"body": "新正文"}), 200)
    assert edited["body"] == "新正文" and edited["like_count"] == 1
    for table, old, new, history, key in (
        ("ratings", rating, changed["rating"], "rating_history", "stars"),
        ("reviews", r1, edited, "review_history", "body"),
    ):
        compare(db, table, new)
        assert new["publication_seq"] == old["publication_seq"] == old["version_seq"]
        assert new["created_at"] == old["created_at"] and new["version_seq"] > old["version_seq"]
        assert state(db)[history] == [(old["publication_seq"], old["version_seq"], old[key],
                                       datetime.fromisoformat(old["updated_at"]))]
        print(history, state(db)[history])
    assert db.execute("SELECT stars FROM ratings WHERE work_id=1 ORDER BY user_id").fetchall() == [(1,), (3,)]
    assert edited in b.get(X).json()["reviews"]

    print("T4-D exact delete scope, stale IDs after republishing")
    before = state(db)
    deleted = accepted(a.delete(path), 200)
    assert db.execute("SELECT count(*) FROM reviews WHERE user_id=1 AND work_id=1").fetchone() == (2,)
    assert deleted["work_id"] == 1 and deleted["publication_seq"] == rating["publication_seq"]
    before["ratings"] = [r for r in before["ratings"] if r[:2] != (1, 1)]
    before["rating_history"] = []
    assert state(db) == before
    new = accepted(a.post(VOTES, json={"stars": 4}), 201)["rating"]
    assert new["publication_seq"] > rating["publication_seq"]
    denied(db, a, "DELETE", path, 404)
    denied(db, a, "PATCH", path, 404, json={"stars": 2})
    before = state(db)
    accepted(a.delete(review), 204)
    before["reviews"] = [r for r in before["reviews"] if r[0] != r1["review_id"]]
    before["review_history"] = []
    before["review_likes"] = [r for r in before["review_likes"] if r[1] != r1["review_id"]]
    assert state(db) == before and len(before["review_likes"]) == 1
    assert edited not in b.get(X).json()["reviews"]
    denied(db, a, "DELETE", review, 404)
    denied(db, a, "PATCH", review, 404, json={"body": "无效"})
    print("PASS 10 tables checked after each deletion, one other like retained")


def race(db):
    with client("bing") as c1, client("bing") as c2, ThreadPoolExecutor(2) as pool:
        results = [pool.submit(c.post, VOTES, json={"stars": i}) for c, i in ((c1, 2), (c2, 4))]
        responses = [r.result() for r in results]
    winner, rejected = sorted(responses, key=lambda r: r.status_code)
    assert (winner.status_code, rejected.status_code) == (201, 409)
    assert rejected.json()["error"]["code"] == "RATING_EXISTS"
    saved = db.execute("SELECT stars FROM ratings WHERE user_id=3 AND work_id=1").fetchall()
    assert saved == [(winner.json()["rating"]["stars"],)]
    print("PASS T5 concurrent creates 201/409 saved", saved)


if __name__ == "__main__":
    check("p09")
    try:
        with connect("p09") as db, client() as guest, client("jia") as a, client("yi") as b:
            sql_constraints(db)
            writes(db, guest, a, b)
            race(db)
    finally:
        reset("p09")
        check("p09")
    print("PASS P09 T4/T5 ratings")
