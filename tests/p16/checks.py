"""Called only by the isolated P17 runner."""
from pathlib import Path
from hashlib import sha256

import psycopg
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import connect
from tests.fixtures import reset, password_for


def rejects(db, sql, code, name):
    try:
        db.execute(sql)
    except psycopg.Error as exc:
        db.execute("ROLLBACK")
        assert (exc.sqlstate, exc.diag.constraint_name) == (code, name), str(exc)
        print("PASS", code, name, exc.diag.message_primary)
        if name == "p16_data_conflicts":
            print(exc.diag.message_detail)
            return exc.diag.message_detail
    else:
        raise AssertionError("Unexpected success")


def snapshot(db):
    return [db.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
            for table in ("ratings","work_rating_stats","review_likes","playlists","list_items")]


def check_sql(profile):
    with connect(profile) as db:
        print("check",db.info.dbname)
        assert db.info.dbname == "douban_"+profile
        assert db.execute("SELECT pg_typeof(stars)::text FROM ratings LIMIT 1").fetchone()==("numeric",)
        for x in ("0.6","1.5","4.8","5.4"):
            before = snapshot(db)
            rejects(db, f"INSERT INTO ratings(user_id,work_id,stars) VALUES(1,1,{x})","23514","ratings_stars_check")
            rejects(db, f"UPDATE ratings SET stars={x} WHERE user_id=1 AND work_id=2","23514","ratings_stars_check")
            assert snapshot(db)==before
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,1.00),(2,1,5)")
        n = db.execute("""SELECT count(*) FROM ratings JOIN reviews USING(work_id)
                          JOIN source_snapshots USING(work_id) JOIN work_tags USING(snapshot_id)
                          WHERE work_id=1""").fetchone()[0]
        stats = db.execute("""SELECT rating_count,star_1,star_5,avg_stars,star_sum
                              FROM work_rating_stats WHERE work_id=1""").fetchone()
        assert n==12 and stats==(2,1,1,3,6)
        print("PASS joined rows",n,"stats",stats)
        rejects(db,"INSERT INTO review_likes VALUES(2,1)","23514","review_likes_no_self")
        rejects(db,"INSERT INTO review_likes VALUES(2,2)","23514","review_likes_no_self")
        rejects(db,"INSERT INTO review_likes VALUES(1,999)","23503","review_likes_review_id_fkey")
        rejects(db,"INSERT INTO review_likes VALUES(999,1)","23503","review_likes_user_id_fkey")
        db.execute("INSERT INTO review_likes VALUES(1,1),(1,2),(3,1)")
        rejects(db,"INSERT INTO review_likes VALUES(1,1)","23505","review_likes_pkey")
        assert db.execute("DELETE FROM review_likes WHERE user_id=3 AND review_id=1").rowcount==1
        db.execute("UPDATE reviews SET body='only first' WHERE review_id=1")
        assert db.execute("SELECT body FROM reviews WHERE review_id=2").fetchone()==("乙评 X 二",)
        db.execute("DELETE FROM reviews WHERE review_id=1")
        assert db.execute("SELECT * FROM review_likes").fetchall()==[(1,2)]
        print("PASS unlike, independent reviews and cascade")
        rejects(db,"INSERT INTO users(username,password_hash,nickname) VALUES('JiA','x','y')",
                "23505","users_username_ci")
        rejects(db,"INSERT INTO playlists(owner_id,name) VALUES(1,'　甲片单 ')",
                "23505","playlists_owner_name_key")
        db.execute("UPDATE playlists SET description=''")
        db.execute("UPDATE list_items SET recommendation=''")


def checks():
    old = Path("tests/p16/p15.sql").read_bytes()
    assert sha256(old).hexdigest()=="f6bc6324e9f4310ae5c89dd1669c80969ec842d8537a11f8fc725c58b8d2d19d"
    upgrade = Path("db/upgrade_p16.sql").read_text("utf8")
    reset("m4")
    with connect("m4","owner") as db:
        db.execute("CREATE DATABASE douban_p15 TEMPLATE template0")
    from scripts.local_db import provision
    provision("p15")
    with connect("p15","owner") as db:
        db.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT USAGE ON SCHEMA public TO PUBLIC")
        db.execute(old.decode("utf8"))
        db.execute("""INSERT INTO users(username,nickname,password_hash) VALUES
            ('jia','甲','x'),('yi','乙','x'),('bing','丙','x');
            INSERT INTO works(site,subject_id) VALUES ('douban_movie','1'),('douban_movie','2');
            INSERT INTO source_snapshots(work_id,version_no,url,retrieved_at,time_source,method,sha256,byte_count,title,year,summary)
            VALUES(1,1,'url',now(),'test','test',repeat('a',64),1,'X',2026,'test');
            INSERT INTO directors(name) VALUES ('甲'),('乙');
            INSERT INTO work_directors VALUES (1,1,2),(1,2,1);
            INSERT INTO tags(name) VALUES('a'),('b');
            INSERT INTO work_tags VALUES (1,1,1),(1,2,2);
            INSERT INTO ratings(user_id,work_id,stars) VALUES (1,2,5),(2,2,3);
            INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'旧'),(2,1,'乙评 X 二'),(3,1,'丙评 X');
            UPDATE reviews SET body='新' WHERE review_id=1;
            INSERT INTO playlists(owner_id,name,description) VALUES(1,'甲片单','x');
            INSERT INTO list_items VALUES(1,2,'x');
            INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2),(2,1);
            UPDATE follow_periods SET end_seq=DEFAULT WHERE follower_id=2;
        """)
    with connect("p15","owner") as db:
        print(db.execute("SHOW server_version").fetchone())


        for x,expected in zip(("0.6","1.5","4.8","5.4"),(1,2,5,5)):
            value = db.execute(f"INSERT INTO ratings(user_id,work_id,stars) VALUES(1,1,{x}) RETURNING stars").fetchone()
            assert value==(expected,)
            print("P15",x,"stored",value[0])
            db.execute("DELETE FROM ratings WHERE work_id=1")
        db.execute("UPDATE ratings SET stars=2 WHERE user_id=1")
        db.execute("INSERT INTO review_likes VALUES(2,1)")
        before = snapshot(db)
        detail = rejects(db,upgrade,"23514","p16_data_conflicts")
        assert '"review_id": 1' in detail and 'self_like' in detail
        assert snapshot(db)==before
        db.execute("DELETE FROM review_likes WHERE user_id=2 AND review_id=1")
        db.execute("INSERT INTO users(username,nickname,password_hash) VALUES ('JIA','other','x')")
        db.execute("INSERT INTO playlists(owner_id,name,description) VALUES (1,'　甲片单 ','test')")
        before = snapshot(db)
        detail = rejects(db,upgrade,"23514","p16_data_conflicts")
        assert all(s in detail for s in ('"JIA"', '"jia"', '"user_id": 4', '"owner_id": 1',
                                         '"playlist_id": 1','"playlist_id": 2','　甲片单 '))
        assert snapshot(db)==before and db.execute("SELECT count(*) FROM users").fetchone()==(4,)
        db.execute("DELETE FROM playlists WHERE playlist_id=2")
        db.execute("DELETE FROM users WHERE user_id=4")
        db.execute("CREATE VIEW public.block_type_change AS SELECT stars FROM ratings")
        before = snapshot(db)
        rejects(db,upgrade,"0A000",None)
        assert snapshot(db)==before
        assert not db.execute("SELECT 1 FROM pg_attribute WHERE attrelid='users'::regclass AND attname='is_demo'").fetchall()
        assert not db.execute("SELECT 1 FROM pg_trigger WHERE tgname='review_likes_no_self'").fetchall()
        db.execute("DROP VIEW public.block_type_change")
        for attempt in (1,2):
            db.execute(upgrade)
            assert snapshot(db)==before
            print("PASS P15 upgrade",attempt,"preserved current, history, view and playlist data")
        upgrade17 = Path("db/upgrade_p17.sql").read_text("utf8")
        rejects(db, upgrade17, "23502", None)
        assert db.execute("SELECT count(*) FROM review_history").fetchone() == (1,)
        db.execute("INSERT INTO source_ratings VALUES(1,7.5,2,10,'sample')")
        db.execute("INSERT INTO review_likes VALUES(1,1)")
        current = snapshot(db)
        start = db.execute("SELECT started_at FROM follow_periods WHERE follower_id=1").fetchone()[0]
        db.execute(upgrade17)
        assert db.execute("SELECT * FROM follows").fetchall() == [(1,2,start)]
        assert db.execute("SELECT name FROM work_directors ORDER BY position").fetchall() == [('乙',),('甲',)]
        assert db.execute("SELECT source_rating,source_rating_locator FROM source_snapshots").fetchone() == (7.5,'sample')
        assert db.execute("SELECT body FROM reviews WHERE review_id=1").fetchone() == ('新',)
        assert snapshot(db)[1:] == current[1:]
        assert db.execute("SELECT user_id,work_id,stars,publication_seq,created_at,updated_at FROM ratings ORDER BY 1,2").fetchall() == [r[:5]+r[6:] for r in current[0]]
        db.execute("DELETE FROM review_likes")
        assert db.execute("SELECT to_regclass('public.snapshots_chars')").fetchone() == (None,)
        preserved = snapshot(db)
    provision("p15")
    provision("p15")
    definitions = []
    for profile in ("m4", "p15"):
        with connect(profile, "owner") as db:
            definitions.append(db.execute("""SELECT indexdef FROM pg_indexes
                WHERE schemaname='public' AND tablename='source_snapshots'
                AND indexname='snapshots_chars'""").fetchone()[0])
            if profile == "p15":
                assert snapshot(db) == preserved
    assert definitions[0] == definitions[1] and "USING gin" in definitions[0]
    print("PASS fresh and twice upgraded search index", definitions[0])
    for profile in ("m4","p15"):
        check_sql(profile)
    check_http()
    check_seed()


def check_http():
    reset("m4")
    app = create_app(profile="m4")
    with connect("m4","owner") as db, TestClient(app) as a, TestClient(app) as b:
        db.execute("""INSERT INTO users(username,nickname,password_hash,is_demo)
                      SELECT 'demo','sample',password_hash,true FROM users WHERE user_id=1""")
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES(4,1,'synthetic')")
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES(4,1,4.0)")
        assert a.post("/api/sessions",json=dict(username="DEMO",password=password_for("m4","jia"))).status_code==401
        x=a.get("/api/works/1").json()
        assert [r["user_id"] for r in x["reviews"] if r["is_demo"]]==[4]
        assert x["stats"]["star_sum"]==4 and x["stats"]["rating_count"]==1
        assert x["sources"][0]["reference_rating"]["value"]==7.5 and len(x["sources"][0]["comments"])==5
        assert a.get("/api/rankings").json()["total"]==2
        for c,u in ((a,"jia"),(b,"yi")):
            assert c.post("/api/sessions",json=dict(username=u,password=password_for("m4",u))).status_code==201
        assert b.post("/api/reviews/1/likes").status_code==403
        assert a.post("/api/reviews/1/likes").status_code==201
        assert a.post("/api/reviews/1/likes").status_code==409
        p=a.post("/api/playlists",json={"name":"optional"}).json()
        assert p["description"]==""
        url="/api/playlists/"+str(p["playlist_id"])
        item=url+"/items/1"
        assert a.post(url+"/items",json={"work_id":1}).json()["recommendation"]==""
        for path,key in ((url,"description"),(item,"recommendation")):
            assert b.patch(path,json={key:"other"}).status_code==403
            assert a.patch(path,json={}).status_code==422
            assert a.patch(path,json={key:None}).status_code==422
            assert a.patch(path,json={key:" text "}).json()[key]=="text"
        conflict=a.post(url+"/items",json={"work_id":1,"recommendation":"lost"})
        assert conflict.status_code==409 and conflict.json()["error"]["message"]=="已在片单中"
        assert a.patch(url,json={"description":" "}).json()["description"]==""
        assert b.get(url).json()["items"][0]["recommendation"]=="text"
        assert a.patch(item,json={"recommendation":""}).json()["recommendation"]==""
        assert a.patch(item+"0",json={"recommendation":""}).status_code==404
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES(1,1,3.000)")
        r=a.get("/api/me/records").json()["ratings"][0]
        assert type(r["stars"]) is int
        result=a.patch("/api/works/1/ratings/"+str(r["publication_seq"]),json={"stars":1}).json()
        assert type(result["old_stars"]) is type(result["rating"]["stars"]) is int
        print("PASS demo login refused, identity, source isolation, rankings, likes 403/409, notes, integer JSON")


def check_seed():
    from scripts.import_data import frozen_movies, load_batch
    from scripts.seed_demo import ACCOUNTS, seed_demo
    from scripts.local_db import provision

    provision("p13b")
    with connect("p13b","owner") as db, TestClient(create_app(profile="p13b")) as guest:
        load_batch(db,frozen_movies(),initial=True)
        def sources():
            return (db.execute("SELECT snapshot_id,source_rating,source_rating_locator FROM source_snapshots ORDER BY snapshot_id").fetchall(),
                    db.execute("SELECT * FROM source_comments ORDER BY snapshot_id,position").fetchall())
        original = sources()
        assert tuple(map(len,original))==(40,200)
        initial=seed_demo(db)
        again=seed_demo(db)
        assert initial==dict(users=2,ratings=80,reviews=80)
        assert again==dict(users=0,ratings=0,reviews=0) and sources()==original
        for user,_ in ACCOUNTS:
            assert guest.post("/api/sessions",json={"username":user,"password":"invalid"}).status_code==401
        ranking=guest.get("/api/rankings?limit=100").json()
        assert ranking["total"]==len(ranking["items"])==40
        raw=dict(db.execute("SELECT work_id,sum(stars) FROM ratings GROUP BY work_id").fetchall())
        assert len(raw)==40
        for item in ranking["items"]:
            wid=item["work"]["work_id"]
            detail=guest.get(f"/api/works/{wid}").json()
            assert len(detail["reviews"])==2 and all(r["is_demo"] for r in detail["reviews"])
            assert detail["stats"]==item["stats"]
            assert detail["stats"]["rating_count"]==2 and detail["stats"]["star_sum"]==raw[wid]
        print("PASS seed",initial,"repeat",again,"40 details and ranking, 40 source scores + 200 comments preserved")


def check_batches(scratch):
    import json
    from unittest import TestCase
    from scripts.import_data import BASELINE, ImportMismatch, counts, main
    from scripts.local_db import provision
    from tests.import_check import movie, state
    from tests.startup_check import main as startup

    path = scratch / "追加.json"
    args = ["--batch", str(path)]
    case = TestCase()

    def batch(*rows):
        path.write_text(json.dumps(rows, ensure_ascii=False, default=float), encoding="utf8")
        main(args)

    # Use an isolated installation for this scenario, including its own HTTP check.
    from unittest.mock import patch
    from app import settings
    from scripts import local_db
    home = scratch / "batch"
    with patch.object(settings, "HOME", home), patch.object(local_db, "HOME", home), \
            patch.object(local_db, "DATA", home / "pgdata"):
        local_db.start()
        try:
            provision("real")
            main()
            with connect("real") as db:
                assert counts(db) == BASELINE
                before = state(db)
                first = movie(99001, "追加影片")
                second = movie(99001, "追加影片新版")
                for bad in (None, {}, dict(second, directors=[123]), dict(second, year=99999)):
                    with case.assertRaisesRegex(ImportMismatch, "row 2"):
                        batch(first, bad)
                    assert state(db) == before
                for invalid in ("[]", "{}", "[", "[NaN]"):
                    path.write_text(invalid, encoding="utf8")
                    with case.assertRaises(ImportMismatch):
                        main(args)
                batch(first, second)
                after = state(db)
                assert counts(db)[:2] == (41, 42)
                batch(second, first)
                assert state(db) == after
            local_db.control("-m", "fast", "-w", "stop")
            local_db.start()
            provision("real")
            main()
            from scripts.seed_demo import seed_demo
            with connect("real", "owner") as owner:
                assert seed_demo(owner) == dict(users=2, ratings=80, reviews=80)
                assert seed_demo(owner) == dict(users=0, ratings=0, reviews=0)
            startup()
            with connect("real") as db:
                assert state(db) == after
            with TestClient(create_app(profile="real")) as client:
                items = client.get("/api/works", params={"q": "追加影片"}).json()["items"]
                assert [item["title"] for item in items] == ["追加影片新版"]
            print("PASS invalid JSON, atomic rollback, append, replay, reboot and seed")
        finally:
            local_db.control("-m", "fast", "-w", "stop")
