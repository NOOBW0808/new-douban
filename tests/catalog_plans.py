"""Compare catalog plans in the existing disposable PostgreSQL test harness."""
from fractions import Fraction
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import psycopg

from app.catalog.queries import PAGE, SEARCH, LATEST
from app.ratings import _RANKINGS
from scripts.import_data import frozen_movies, load_batch
from tests.sql.run import run_cluster


# Reference query from 3a88f9b. Bound its quadratic comparison to 1,000 works.
OLD_RANKINGS = LATEST + """
, scored AS (
    SELECT * FROM work_rating_stats WHERE rating_count > 0
)
SELECT s.work_id, s.rating_count, s.star_sum, s.avg_stars::text, s.display_stars::text,
       s.star_1, s.star_2, s.star_3, s.star_4, s.star_5, l.title, l.year,
       1 + (SELECT count(*) FROM scored h
            WHERE (h.star_sum::numeric * s.rating_count, h.rating_count) >
                  (s.star_sum::numeric * h.rating_count, s.rating_count)) AS rank_no
FROM scored s LEFT JOIN latest l USING (work_id)
ORDER BY rank_no, s.work_id LIMIT %s OFFSET %s
"""


def compare(db, name, alternatives):
    results, timings = [], [[] for _ in alternatives]
    for query, args in alternatives:
        results.append(db.execute(query, args).fetchall())
    assert results[0] == results[1], name
    for iteration in range(5):
        for i in (range(2) if iteration % 2 == 0 else (1, 0)):
            query, args = alternatives[i]
            plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query, args).fetchone()[0][0]
            node = plan["Plan"]
            timings[i].append((plan["Execution Time"], node["Shared Hit Blocks"] + node["Shared Read Blocks"]))
            if iteration == 0:
                def paths(n):
                    yield n.get("Index Name", n["Node Type"])
                    for child in n.get("Plans", []):
                        yield from paths(child)
                print(name, i, sorted(set(paths(node))))
    print(name, "equal", len(results[0]) if name in ("stats20", "rank1000") else results[0][0][0], "median ms/blocks",
          [tuple(map(median, zip(*values))) for values in timings], flush=True)


def experiment(env, database):
    with psycopg.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                         password=env["PGPASSWORD"], dbname=database, prepare_threshold=None) as db:
        load_batch(db, frozen_movies(), initial=True)
        print(db.execute("SELECT version(), current_setting('lc_ctype')").fetchone())
        def search(word, tags, title):
            params = dict(q=word, tags=tags, limit=20000, offset=0)
            compare(db, title, [(PAGE, params), (SEARCH, params)])

        db.execute("ANALYZE")
        search("海", [], "real40")
        db.execute("""
            INSERT INTO works(site,subject_id)
            SELECT 'douban_movie', (9000000000+i)::text FROM generate_series(1,10000) i;
            INSERT INTO source_snapshots(work_id,version_no,url,retrieved_at,time_source,
                                         method,sha256,byte_count,title,year,summary,source_rating,source_rating_locator)
            SELECT work_id,v,'sample',now(),'synthetic','test',repeat(v::text,64),10,
                   CASE WHEN v=2 THEN '新版'
                        WHEN work_id%100=0 THEN '银河' WHEN work_id%101=0 THEN '河银'
                        WHEN work_id%103=0 THEN '银银河%_É' ELSE '普通电影' END || work_id,2026,'测试',8,'test'
            FROM works CROSS JOIN generate_series(1,2) v
            WHERE work_id>40 AND (v=1 OR work_id%200=0);
            INSERT INTO work_releases SELECT snapshot_id,1,current_date,'中国','地区' FROM source_snapshots WHERE work_id>40;
            INSERT INTO work_directors SELECT snapshot_id,1,'导演' FROM source_snapshots WHERE work_id>40;
            INSERT INTO work_tags SELECT snapshot_id,1,1 FROM source_snapshots WHERE work_id>40;
            INSERT INTO work_tags SELECT snapshot_id,2,2 FROM source_snapshots WHERE work_id>40 AND work_id%2=0;
            INSERT INTO source_comments SELECT snapshot_id,'1',1,'测试' FROM source_snapshots WHERE work_id>40;
            INSERT INTO users(username,password_hash,nickname) SELECT 'bench'||i,'disabled','测试' FROM generate_series(1,4) i;
            INSERT INTO ratings(user_id,work_id,stars) SELECT user_id,work_id,1+(work_id+user_id)%5 FROM works CROSS JOIN users;
            ANALYZE;
        """)
        # Rebuild after bulk insertion so the GIN pending list does not dominate reads.
        db.execute("REINDEX INDEX snapshots_chars")
        db.execute("ANALYZE source_snapshots")
        print("GIN bytes", db.execute("SELECT pg_relation_size('snapshots_chars')").fetchone()[0])
        for q,t in [("银河",[]), ("银", [1,2]), ("银银",[]), ("普通",[]), ("河%_É",[]), ("新版",[])]:
            search(q,t,q)
        with db.transaction(force_rollback=True):
            db.execute("DROP INDEX snapshots_chars")
            search("银河", [], "no_index")
        check_rankings(db)
        base = """SELECT work_id,rating_count,star_sum,star_1,star_2,star_3,star_4,star_5
                  FROM work_rating_stats WHERE work_id <= 20 ORDER BY work_id"""
        local = """SELECT w.work_id,v.* FROM works w CROSS JOIN LATERAL (
                     SELECT count(*),coalesce(sum(stars),0),count(*) FILTER(WHERE stars=1),
                     count(*) FILTER(WHERE stars=2), count(*) FILTER(WHERE stars=3),
                     count(*) FILTER(WHERE stars=4), count(*) FILTER(WHERE stars=5)
                     FROM ratings r WHERE r.work_id=w.work_id) v
                   WHERE w.work_id <=20 ORDER BY w.work_id"""
        compare(db, "stats20", [(base,None),(local,None)])


def check_rankings(db):
    db.execute("UPDATE ratings SET stars=5 WHERE work_id%7=0")
    db.execute("DELETE FROM ratings WHERE user_id=4 AND work_id%9=0")
    db.execute("ANALYZE")
    old = OLD_RANKINGS.replace("WHERE rating_count > 0", "WHERE rating_count > 0 AND work_id <= 1000")
    new = _RANKINGS.replace("WHERE s.rating_count > 0", "WHERE s.rating_count > 0 AND s.work_id <= 1000")
    assert old != OLD_RANKINGS and new != _RANKINGS
    reference = db.execute(old, (1000, 0)).fetchall()
    assert len(reference) == 1000 and reference == db.execute(new, (1000, 0)).fetchall()
    compare(db, "rank1000", [(old, (20, 0)), (new, (20, 0))])
    rows = db.execute(_RANKINGS, (20000, 0)).fetchall()
    expected = sorted((-Fraction(total, n), -n, wid) for wid, n, total in db.execute(
        "SELECT work_id, count(*), sum(stars::smallint) FROM ratings GROUP BY work_id"))
    assert len(rows) == len(expected) == 10040
    for pos, (row, item) in enumerate(zip(rows, expected)):
        if not pos or item[:2] != expected[pos - 1][:2]:
            rank = pos + 1
        assert row[0] == item[2] and row[-1] == rank and row[-3] is not None
    print("PASS exact Fraction ranks from votes", len(rows))
    times = []
    for _ in range(5):
        plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + _RANKINGS, (20, 0)).fetchone()[0][0]
        times.append(plan["Execution Time"])
    print("rank10040 first 20 median ms", median(times))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    with TemporaryDirectory(prefix="catalog-plans-") as folder:
        run_cluster(Path(folder), [], experiment)
