"""Synthetic local profiles only. No registration, sessions or HTTP routes."""
from app.passwords import hash_password, verify_password
from app.settings import connect, TESTS
from scripts.import_data import load_batch
from scripts.local_db import provision, secret
from tests.import_check import movie

ACCOUNTS = {"jia": "甲", "yi": "乙", "bing": "丙"}


def password_for(profile, username):
    if profile not in TESTS or username not in ACCOUNTS:
        raise ValueError("Unknown test account")
    return secret(f"fixture_{profile}_{username}")


def reset(profile):
    if profile not in TESTS:
        raise ValueError("Only an isolated test profile may be reset")
    provision(profile)
    with connect(profile, "owner") as db, db.transaction():
        if db.execute("SELECT current_database()").fetchone() != ("douban_" + profile,):
            raise RuntimeError("Refusing to reset another database")
        db.execute("SET LOCAL lock_timeout = '5s'")
        db.execute("TRUNCATE users,works,directors,tags RESTART IDENTITY CASCADE")
        db.execute("ALTER SEQUENCE activity_seq RESTART WITH 1")
        x, y = movie(9001,"测试 X"), movie(9002,"测试 Y")
        y["genres"] = ["乙类"]
        load_batch(db,[x,y])
        for username, nick in ACCOUNTS.items():
            db.execute("INSERT INTO users(username,nickname,password_hash) VALUES (%s,%s,%s)",
                       (username,nick,hash_password(password_for(profile,username))))
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,2,5),(2,2,3)")
        db.execute("INSERT INTO work_statuses(user_id,work_id,status) VALUES (1,2,'看过')")
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES "
                   "(2,1,'乙评 X 一'),(2,1,'乙评 X 二'),(3,1,'丙评 X')")
        db.execute("INSERT INTO playlists(owner_id,name,description) VALUES (1,'甲片单','测试片单')")
        db.execute("INSERT INTO list_items(playlist_id,work_id,recommendation) VALUES (1,2,'甲推荐 Y')")


def check(profile):
    if profile not in TESTS:
        raise ValueError(profile)
    with connect(profile) as db:
        rows = db.execute("SELECT user_id,username,password_hash FROM users ORDER BY user_id").fetchall()
        assert [(i,u) for i,u,_ in rows]==[(1,"jia"),(2,"yi"),(3,"bing")]
        for _,username,stored in rows:
            assert verify_password(password_for(profile,username),stored)
            assert not verify_password("wrong",stored)
        stats = db.execute("SELECT work_id,rating_count,display_stars,star_3,star_5 FROM work_rating_stats ORDER BY 1").fetchall()
        assert stats==[(1,0,None,0,0),(2,2,4,1,1)]
        assert db.execute("SELECT snapshot_id,tag_id FROM work_tags ORDER BY 1,2").fetchall()==[(1,1),(1,2),(2,2)]
        assert db.execute("SELECT review_id,user_id,work_id,publication_seq FROM reviews ORDER BY 1").fetchall()==[
            (1,2,1,3),(2,2,1,4),(3,3,1,5)]
        assert db.execute("SELECT user_id,work_id,status FROM work_statuses").fetchall()==[(1,2,"看过")]
        assert db.execute("SELECT playlist_id,owner_id,work_id,recommendation FROM playlists JOIN list_items "
                          "USING(playlist_id)").fetchall()==[(1,1,2,"甲推荐 Y")]
        for table in ("review_likes","auth_sessions","follow_periods","rating_history","review_history"):
            assert db.execute("SELECT count(*) FROM "+table).fetchone()==(0,)
        print("PASS",db.info.dbname,"3 credentials verified (correct/wrong), stats",stats,
              "X:2 tags,3 reviews; status,playlist,empty interactions OK")
