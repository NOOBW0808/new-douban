"""Run with python -B -m tests.test_seed_demo in a disposable PostgreSQL cluster."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import settings
from app.main import create_app
from app.passwords import verify_password
from scripts import local_db
from scripts.import_data import BASELINE, ImportMismatch, counts, frozen_movies, load_batch
from scripts.seed_demo import ACCOUNTS, DISABLED, seed_demo


def check(db):
    case = TestCase()
    case.assertEqual(db.info.dbname, "douban_p09")
    with case.assertRaisesRegex(ImportMismatch, "快照"):
        seed_demo(db)
    load_batch(db, frozen_movies(), initial=True)
    # A normal user has taken the second name. Even the first user's inserts must roll back.
    username, nickname = ACCOUNTS[1]
    for existing in (username, username.upper()):
        with db.transaction(force_rollback=True):
            original = db.execute(
                "INSERT INTO users(username,nickname,password_hash) VALUES (%s,%s,%s) RETURNING *",
                (existing, nickname, DISABLED),
            ).fetchone()
            with case.assertRaisesRegex(ImportMismatch, "用户名冲突"):
                seed_demo(db)
            case.assertEqual(db.execute("SELECT * FROM users").fetchall(), [original])
            for table in ("ratings", "reviews"):
                case.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone(), (0,))
            print("PASS username conflict and rollback", existing)

    case.assertEqual(seed_demo(db), dict(users=2, ratings=80, reviews=80))
    case.assertEqual(db.execute("SELECT count(*) FROM work_rating_stats WHERE rating_count=2").fetchone(), (40,))
    case.assertEqual(db.execute("""SELECT count(DISTINCT work_id),count(DISTINCT body) FROM reviews
        JOIN users USING(user_id) WHERE is_demo AND body LIKE '【演示短评】%'""").fetchone(), (40, 80))
    case.assertEqual(db.execute("SELECT count(*) FROM users WHERE is_demo").fetchone(), (2,))
    rid, wid = db.execute("SELECT review_id,work_id FROM reviews ORDER BY review_id LIMIT 1").fetchone()
    with TestClient(create_app(profile="p09")) as client:
        for username, _ in ACCOUNTS:
            case.assertFalse(verify_password(DISABLED, DISABLED))
            response = client.post("/api/sessions", json=dict(username=username, password=DISABLED))
            case.assertEqual(response.status_code, 401)
            case.assertNotIn("sid", response.cookies)
        member = dict(username="reader", password="only-for-test")
        case.assertEqual(client.post("/api/users", json=dict(**member, nickname="读者")).status_code, 201)
        case.assertEqual(client.post("/api/sessions", json=member).status_code, 201)
        case.assertEqual(client.post(f"/api/reviews/{rid}/likes").status_code, 201)
    uid, = db.execute("SELECT user_id FROM users WHERE NOT is_demo").fetchone()
    db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (%s,%s,1)", (uid,wid))
    db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (%s,%s,'读者原文')", (uid,wid))

    def state():
        return [db.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
                for table in ("users", "ratings", "reviews", "review_likes")]

    before = state()
    case.assertEqual(seed_demo(db), dict(users=0, ratings=0, reviews=0))
    case.assertEqual(state(), before)
    case.assertEqual(db.execute("SELECT count(*) FROM review_likes WHERE review_id=%s", (rid,)).fetchone(), (1,))
    case.assertEqual(db.execute("SELECT rating_count FROM work_rating_stats WHERE work_id=%s", (wid,)).fetchone(), (3,))
    with db.transaction(force_rollback=True):
        db.execute("UPDATE reviews SET body='已改动' WHERE review_id=%s", (rid,))
        with case.assertRaisesRegex(ImportMismatch, "内容冲突"):
            seed_demo(db)
        case.assertEqual(db.execute("SELECT body FROM reviews WHERE review_id=%s", (rid,)).fetchone(), ("已改动",))
    case.assertEqual(counts(db), BASELINE)


def main():
    with TemporaryDirectory(prefix="douban-demo-") as folder:
        home = Path(folder)
        with patch.object(settings, "HOME", home), patch.object(local_db, "HOME", home), \
                patch.object(local_db, "DATA", home / "pgdata"):
            local_db.start()
            try:
                local_db.provision("p09")
                with settings.connect("p09", "owner") as db:
                    check(db)
            finally:
                local_db.control("-m", "fast", "-w", "stop")
    print("PASS 40 movies, 2 demo users, 80 ratings, 80 reviews, login denied, like, replay, rollback")


if __name__ == "__main__":
    main()
