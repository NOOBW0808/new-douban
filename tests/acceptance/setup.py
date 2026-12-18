"""Keep the project's synthetic baseline. Only p13a has its data reset."""
from hashlib import sha256
import json
from uuid import uuid4

from app.passwords import hash_password, verify_password
from app.settings import ROOT
from tests.fixtures import ACCOUNTS, password_for
from tests.import_check import movie
from scripts.import_data import frozen_movies, load_batch, SOURCE_TABLES, counts
from .audit import PROFILE, log, connection


def restore():
    # Do not invoke provision(), which additionally connects to the maintenance DB.
    with connection("owner") as db, db.transaction():
        db.execute("SET LOCAL lock_timeout='5s'")
        db.execute("TRUNCATE users,works,directors,tags RESTART IDENTITY CASCADE")
        db.execute("ALTER SEQUENCE activity_seq RESTART WITH 1")
        x,y = movie(9001,"测试 X"),movie(9002,"测试 Y")
        y["genres"] = ["乙类"]
        load_batch(db,[x,y])
        for name,nick in ACCOUNTS.items():
            db.execute("INSERT INTO users(username,nickname,password_hash) VALUES (%s,%s,%s)",
                       (name,nick,hash_password(password_for(PROFILE,name))))
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,2,5),(2,2,3)")
        db.execute("INSERT INTO work_statuses(user_id,work_id,status) VALUES (1,2,'看过')")
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'乙评 X 一'),(2,1,'乙评 X 二'),(3,1,'丙评 X')")
        db.execute("INSERT INTO playlists(owner_id,name,description) VALUES (1,'甲片单','测试片单')")
        db.execute("INSERT INTO list_items(playlist_id,work_id,recommendation) VALUES (1,2,'甲推荐 Y')")


def imports(package=False):
    log.group("T1","已有 p13a，独立空 schema，仅用 P02 离线文件")
    movies = frozen_movies()
    if package:
        # Only the original archive can attest the HTML bytes. Keep this case distinct.
        for movie_row in movies:
            source = movie_row["source"]
            key = source["subject_id"]
            meta = json.loads((ROOT / "data/raw" / key / "source.json").read_bytes())
            log.action(key=key, source_matches={"site": "douban_movie", **meta} == source)
        log.verify("交付版核对 40 份来源元数据与固定清洗文件，未读取 HTML", 40,
                   sum(step["source_matches"] for step in log.steps), case_id="T1-01M")
    else:
        for m in movies:
            source = m["source"]
            folder = ROOT/"data/raw"/source["subject_id"]
            raw = (folder/"page.html").read_bytes()
            meta = json.loads((folder/"source.json").read_bytes())
            log.action(key=source["subject_id"], bytes=len(raw), sha256=sha256(raw).hexdigest(),
                       source_matches=all(source[k]==v for k,v in meta.items()))
        log.verify("逐片核对 40 份原件、来源元数据与清洗摘要",40,
                   sum(s["source_matches"] and s["bytes"]==m["source"]["bytes"] and s["sha256"]==m["source"]["sha256"]
                       for s,m in zip(log.steps,movies)))
    schema = "p13a_"+uuid4().hex
    ddl = (ROOT/"db/schema.sql").read_text("utf8").replace("public",schema)
    with connection("owner") as db:
        db.execute("CREATE SCHEMA "+schema)
        try:
            db.execute("SET search_path TO pg_catalog,"+schema)
            sql = "SELECT count(*) FROM pg_tables WHERE schemaname=%s"
            before = db.execute(sql,(schema,)).fetchone()[0]
            db.execute(ddl)
            after = db.execute(sql,(schema,)).fetchone()[0]
            log.action(schema=schema,ddl="db/schema.sql public → "+schema,sql=sql)
            log.verify("隔离建表，比较前后表数", [0,20], [before,after])
            totals = (40,40,75,50,50,18,104,40,200)
            for action in ["new","reuse"]:
                start,end,rows = load_batch(db,movies,initial=True)
                with connection("owner") as independent:
                    independent.execute("SET search_path TO pg_catalog,"+schema)
                    query = """SELECT site,subject_id,version_no,title,year,summary,
                        ARRAY(SELECT name FROM work_tags JOIN tags USING(tag_id)
                            WHERE snapshot_id=s.snapshot_id ORDER BY position),
                        ARRAY(SELECT name FROM work_directors JOIN directors USING(director_id)
                            WHERE snapshot_id=s.snapshot_id ORDER BY position),
                        value, ARRAY(SELECT body FROM source_comments WHERE snapshot_id=s.snapshot_id ORDER BY position)
                        FROM works JOIN source_snapshots s USING(work_id) JOIN source_ratings USING(snapshot_id)
                        ORDER BY subject_id"""
                    result = independent.execute(query).fetchall()
                    actual = counts(independent)
                wanted = sorted([(m["source"]["site"],m["source"]["subject_id"],1,m["title"],m["year"],m["summary"],
                                  m["genres"],m["directors"],m["rating"]["value"],[c["text"] for c in m["comments"]])
                                 for m in movies],key=lambda row:row[1])
                log.action(input="frozen_movies → load_batch(initial=True)", tables=SOURCE_TABLES, audit=rows,
                           query=query, readback=[[r[1],r[3],r[6],r[7],r[8],len(r[9])] for r in result])
                log.verify(action+"，提交后另连逐片读回、核 9 表",
                           [(0,)*9 if action=="new" else totals,totals,totals,40,True],
                           [start,end,actual,sum(r[4]==action for r in rows),wanted==result])
        finally:
            db.execute("ROLLBACK") if db.info.transaction_status else None
            db.execute("DROP SCHEMA "+schema+" CASCADE")
            print("T1 removed isolated schema",schema)
