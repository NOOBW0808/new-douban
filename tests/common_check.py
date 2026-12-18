"""No application business endpoints. Temporary test routes only exist on a test instance."""
from fastapi import APIRouter, Request
from fastapi.testclient import TestClient
import psycopg

from app.db import transaction
from app.main import create_app
from app.settings import connect
from scripts.import_data import BASELINE, counts
from scripts.seed_demo import ACCOUNTS, SAMPLES


def main():
    dummy = APIRouter()

    @dummy.get("/probe")
    def probe(request: Request, n: int):
        with transaction(request) as db:
            assert db is request.state.db
            assert db.execute("SHOW transaction_read_only").fetchone()==("on",)
            assert db.execute("SHOW transaction_isolation").fetchone()==("repeatable read",)
            return {"n":n}

    @dummy.get("/db-error")
    def fail(request: Request):
        with transaction(request) as db:
            db.execute("SELECT 1/0")

    with TestClient(create_app(dummy,profile="real")) as client:
        for path,status,code in [("/health",200,None),("/api/probe?n=2",200,None),
                                 ("/missing",404,"NOT_FOUND"),("/api/probe?n=bad",422,"INVALID_INPUT"),
                                 ("/api/db-error",500,"INTERNAL_ERROR")]:
            response = client.get(path)
            assert response.status_code==status, response.status_code
            if code:
                assert response.json()["error"]["code"]==code
                assert set(response.json()["error"])=={"code","message","field"}
            print("PASS",path,response.status_code,response.json())
    with connect("real") as db:
        assert counts(db)==BASELINE
        for table in ("rating_history","review_history"):
            db.execute("SELECT * FROM "+table)
            for privilege in ("INSERT","DELETE","UPDATE","TRUNCATE","TRIGGER"):
                assert not db.execute("SELECT has_table_privilege(%s,%s)",(table,privilege)).fetchone()[0]
        for sql in ("DELETE FROM rating_history","UPDATE review_history SET body='test' WHERE false",
                    "SELECT setval('activity_seq',1)", "INSERT INTO works DEFAULT VALUES"):
            try:
                with db.transaction(force_rollback=True):
                    db.execute(sql)
            except psycopg.errors.InsufficientPrivilege as e:
                print("EXPECTED",db.info.user,e.sqlstate,sql.split()[0])
            else:
                raise AssertionError(sql)
        for table in ("auth_sessions","work_statuses","rating_history",
                      "review_history","playlists","list_items","review_likes","follow_periods"):
            assert db.execute("SELECT count(*) FROM "+table).fetchone()==(0,)
        accounts = db.execute("SELECT username,nickname,is_demo FROM users ORDER BY username").fetchall()
        if accounts:
            assert accounts == sorted((name, nick, True) for name, nick in ACCOUNTS)
        expected = [(name, subject, stars, "【演示短评】" + body)
                    for subject, samples in SAMPLES.items()
                    for (name, _), (stars, body) in zip(ACCOUNTS, samples)] if accounts else []
        actual = db.execute("""
            SELECT username, subject_id, stars, body
            FROM ratings FULL JOIN reviews USING (user_id,work_id)
            JOIN users USING (user_id) JOIN works USING (work_id)
        """).fetchall()
        assert sorted(actual) == sorted(expected)
        print("PASS",db.info.dbname,counts(db),"demo accounts",len(accounts),"rating/review pairs",len(actual))
    with connect("real","loader") as db:
        assert db.execute("SELECT has_table_privilege('users','INSERT'),has_table_privilege('reviews','INSERT')").fetchone()==(False,False)
        print("PASS",db.info.user,"no user or review inserts")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
