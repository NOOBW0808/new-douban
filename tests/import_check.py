"""Serial P06 rollback checks in douban_importcheck only."""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256

from app.settings import connect
from scripts.import_data import BASELINE, SOURCE_TABLES, ImportMismatch, counts, load_batch
from scripts.local_db import provision


def movie(number, title):
    key = str(number)
    url = f"https://movie.douban.com/subject/{key}/"
    return dict(source=dict(site="douban_movie",subject_id=key,url=url,method="synthetic",
                            time_source="fixture",bytes=123,retrieved_at="2026-01-01T00:00:00+00:00",
                            sha256=sha256(title.encode()).hexdigest()),
                title=title,year=2026,summary="合成数据",
                releases=[dict(date="2026-01-01",label="测试地区",kind="地区")],
                directors=["测试导演"],genres=["甲类","乙类"],
                rating=dict(value=Decimal("7.5"),worst=2,best=10,source="fixture"),
                comments=[dict(source_id=str(i),text=f"测试来源短评{i}",source="douban_movie",source_url=url)
                          for i in range(1,6)])


def state(db):
    return [db.execute(f"SELECT * FROM {t} ORDER BY 1,2").fetchall() for t in SOURCE_TABLES]


def main():
    provision("importcheck")
    with connect("importcheck","owner") as admin, connect("importcheck","loader") as db:
        assert admin.info.dbname == db.info.dbname == "douban_importcheck"
        admin.execute("TRUNCATE works, directors, tags RESTART IDENTITY CASCADE")
        original = movie(9002,"original")
        load_batch(db,[original])
        baseline = state(db)
        print("db",db.info.dbname,db.info.user,"baseline",counts(db))

        def reject(case, mutated, reason):
            try:
                load_batch(db,[movie(9001,"first valid row"), mutated])
            except ImportMismatch as exc:
                assert "9002" in str(exc) and reason in str(exc), exc
                assert state(db) == baseline
                print("ROLLBACK",case,exc,"all 9 tables unchanged")
            else:
                raise AssertionError(case)

        bad = deepcopy(original)
        del bad["rating"]
        reject("missing rating",bad,"rating")
        bad = deepcopy(original)
        bad["comments"].pop()
        reject("short by one",bad,"comments count")
        bad = deepcopy(original)
        bad["comments"][0]["source_url"] += "wrong"
        reject("bad URL",bad,"source_url")
        bad = deepcopy(original)
        bad["title"] = "different"
        reject("digest conflict",bad,"title mismatch")
        # Force a real stored gap on a new snapshot in this disposable database only.
        admin.execute("""CREATE OR REPLACE FUNCTION test_gap() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN IF NEW.source_id='5' THEN NEW.position:=6; END IF; RETURN NEW; END $$""")
        admin.execute("CREATE OR REPLACE TRIGGER test_gap BEFORE INSERT ON source_comments "
                      "FOR EACH ROW WHEN (NEW.source_id='5' AND NEW.body='inject') EXECUTE FUNCTION test_gap()")
        try:
            bad = movie(9002,"gap")
            bad["comments"][-1]["text"] = "inject"
            reject("position gap",bad,"comments position 5")
        finally:
            admin.execute("DROP TRIGGER test_gap ON source_comments")
            admin.execute("DROP FUNCTION test_gap()")
        second = movie(9002,"second")
        second["rating"]["value"] = Decimal("8.5")
        second["comments"][0]["text"] = "new version"
        load_batch(db,[second])
        versions = db.execute("""SELECT work_id,version_no,title,value,body FROM source_snapshots
            JOIN source_ratings USING(snapshot_id) JOIN source_comments USING(snapshot_id)
            WHERE position=1 ORDER BY version_no""").fetchall()
        assert versions==[(1,1,"original",Decimal("7.5"),"测试来源短评1"),(1,2,"second",Decimal("8.5"),"new version")]
        saved = state(db)
        load_batch(db,[second,original])
        assert state(db)==saved
        print("PASS versions and replay",versions)
    with connect("real") as real:
        assert counts(real)==BASELINE
        print("PASS real unchanged",counts(real))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
