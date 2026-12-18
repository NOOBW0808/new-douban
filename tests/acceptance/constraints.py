from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import psycopg

from .audit import log, api, standard, read, connection

INSERT = "INSERT INTO ratings(user_id,work_id,stars) VALUES "
R = "/works/1/ratings"


def constraints():
    standard("T5","仅甲登录，X 无票，Y 有甲乙两票")
    for data in (0,6,3.5,4.0,True,"4",None,{}):
        body = {} if data=={} else {"stars":data}
        err = api(1,"POST",R,body,422,"INVALID_INPUT")
        log.verify("API 非法输入 "+repr(body),["INVALID_INPUT",[]],
                   [err["error"]["code"],read("SELECT stars FROM ratings WHERE work_id=1")])
    seed = [INSERT+"(1,1,5)",INSERT+"(2,1,1)","INSERT INTO review_likes(user_id,review_id) VALUES(1,1)",
            "INSERT INTO follow_periods(follower_id,followed_id) VALUES(1,2)"]
    with connection() as db:
        for sql in seed:
            cur = db.execute(sql)
            log.action(sql=sql,rows=cur.rowcount)
    log.verify("合法对照，同人换片、同片换人、赞、关注",[1]*4,[r["rows"] for r in log.steps])
    cases = [
        ("users","INSERT INTO users(username,nickname,password_hash) SELECT username,nickname,password_hash FROM users WHERE user_id=1","23505","users_username_ci","用户名唯一"),
        ("ratings",INSERT+"(1,1,2)","23505","ratings_pkey","同人同片重复"),
        ("ratings",INSERT+"(3,1,0)","23514","ratings_stars_check","未打分者 0 星"),
        ("ratings",INSERT+"(3,1,6)","23514","ratings_stars_check","未打分者 6 星"),
        ("ratings",INSERT+"(3,1,NULL)","23502","stars","非空列"),
        ("ratings",INSERT+"(3,99,3)","23503","ratings_work_id_fkey","作品外键"),
        ("list_items","INSERT INTO list_items(playlist_id,work_id,recommendation) VALUES(1,2,'重复')","23505","list_items_pkey","同单同片组合键"),
        ("review_likes",seed[2],"23505","review_likes_pkey","同人同评组合键"),
        ("follow_periods",seed[3],"23505","one_open_follow","开放段单向唯一"),
        ("follow_periods","INSERT INTO follow_periods(follower_id,followed_id) VALUES(3,3)","23514","no_self_follow","自关注")
    ]
    for table,sql,state,constraint,reason in cases:
        q = "SELECT "+("user_id,username,nickname" if table=="users" else "*")+" FROM "+table+" ORDER BY 1,2"
        before = read(q)
        actual = None
        with connection() as db:
            try:
                with db.transaction():
                    db.execute(sql)
            except psycopg.Error as e:
                actual = [e.sqlstate,e.diag.constraint_name or e.diag.column_name]
                log.action(sql=sql,error=e.diag.message_primary,rule=actual)
        after = read(q)
        log.verify("SQL "+reason+" 后复查原表",[[state,constraint],True],[actual,before==after])


def concurrent():
    standard("C","两个独立事务同写甲 X，初始无票",())
    ready = Barrier(2,timeout=8)

    def insert(star):
        with connection() as db:
            pid = db.info.backend_pid
            sql = INSERT+"(1,1,%s) RETURNING publication_seq"
            try:
                with db.transaction():
                    db.execute("SET LOCAL statement_timeout='8s'")
                    tx = db.execute("SELECT txid_current()").fetchone()[0]
                    ready.wait()
                    seq = db.execute(sql,(star,)).fetchone()[0]
                    db.execute("SELECT pg_sleep(0.15)")
                return dict(pid=pid,tx=tx,stars=star,sql=sql,result="COMMIT",publication_seq=seq)
            except psycopg.Error as e:
                return dict(pid=pid,tx=tx,stars=star,sql=sql,result="ROLLBACK",state=e.sqlstate,
                            constraint=e.diag.constraint_name,error=e.diag.message_primary)
    with ThreadPoolExecutor(max_workers=2) as pool:
        pair = list(pool.map(insert,[2,5]))
    log.action(pair=pair)
    committed = [(a["stars"],a["publication_seq"]) for a in pair if a["result"]=="COMMIT"]
    rejected = [(a.get("state"),a.get("constraint")) for a in pair if a["result"]=="ROLLBACK"]
    rows = read("SELECT stars,publication_seq FROM ratings WHERE user_id=1 AND work_id=1")
    log.verify("双连接并发、第三连接复查",[2,1,[("23505","ratings_pkey")],1,True],
               [len({a["pid"] for a in pair}),len(committed),rejected,len(rows),committed==rows])
