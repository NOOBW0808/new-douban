"""P06. Load the frozen P02 export into the dedicated local PostgreSQL database."""
import hashlib
import json
import re
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data/clean"
SOURCE_TABLES = ("works", "source_snapshots", "work_releases", "directors",
                 "work_directors", "tags", "work_tags", "source_ratings", "source_comments")
BASELINE = (40, 40, 75, 50, 50, 18, 104, 40, 200)
MOVIES_SHA = "abeb9359e4c6fce83a6831041a0c934030eb1a26ba26e121426d8a76789699f7"


class ImportMismatch(ValueError):
    pass


def require(condition, field):
    if not condition:
        raise ImportMismatch(field)


def frozen_movies():
    raw = (CLEAN / "movies.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MOVIES_SHA, "P02 movies.json SHA-256")
    require(json.loads((CLEAN / "exceptions.json").read_bytes()) == [], "P02 exceptions")
    movies = json.loads(raw, parse_float=Decimal)
    require(len(movies) == len({m["source"]["subject_id"] for m in movies}) == 40, "P02 subjects")
    return movies


def validate(m):
    s = m["source"]
    require(s["site"] == "douban_movie" and re.fullmatch("[0-9]+", s["subject_id"]), "source key")
    require(s["url"] == f"https://movie.douban.com/subject/{s['subject_id']}/", "source.url")
    require(datetime.fromisoformat(s["retrieved_at"]).utcoffset() is not None, "source.retrieved_at")
    require(type(s["bytes"]) is int and type(m["year"]) is int, "bytes/year")
    for field in ("releases", "directors", "genres", "comments"):
        require(isinstance(m.get(field), list) and m[field], field)
    for i, c in enumerate(m["comments"], 1):
        require((c["source"], c["source_url"]) == (s["site"], s["url"]), f"comments[{i}].source_url")
    require(isinstance(m.get("rating"), dict), "rating")
    r = m["rating"]
    require((r["worst"], r["best"]) == (2, 10) and type(r["value"]) in (int, Decimal)
            and 2 <= r["value"] <= 10, "rating scale")


def insert_snapshot(db, wid, version, m):
    s = m["source"]
    sid = db.execute("""INSERT INTO source_snapshots
        (work_id,version_no,url,retrieved_at,time_source,method,sha256,byte_count,title,year,summary)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING snapshot_id""",
        (wid,version,s["url"],s["retrieved_at"],s["time_source"],s["method"],s["sha256"],
         s["bytes"],m["title"],m["year"],m["summary"])).fetchone()[0]
    for i, d in enumerate(m["releases"], 1):
        db.execute("INSERT INTO work_releases(snapshot_id,position,release_date,label,kind) VALUES (%s,%s,%s,%s,%s)",
                   (sid,i,d["date"],d["label"],d["kind"]))
    # A credit is local to this snapshot. A matching name alone cannot identify a person.
    for i, name in enumerate(m["directors"], 1):
        did = db.execute("INSERT INTO directors(name) VALUES (%s) RETURNING director_id", (name,)).fetchone()[0]
        db.execute("INSERT INTO work_directors(snapshot_id,director_id,position) VALUES (%s,%s,%s)", (sid,did,i))
    for i, name in enumerate(m["genres"], 1):
        db.execute("INSERT INTO tags(name) SELECT %s WHERE NOT EXISTS (SELECT 1 FROM tags WHERE name=%s) "
                   "ON CONFLICT (name) DO NOTHING", (name,name))
        db.execute("INSERT INTO work_tags(snapshot_id,tag_id,position) SELECT %s,tag_id,%s FROM tags WHERE name=%s",
                   (sid,i,name))
    r = m["rating"]
    db.execute("INSERT INTO source_ratings(snapshot_id,value,worst,best,locator) VALUES (%s,%s,%s,%s,%s)",
               (sid,r["value"],r["worst"],r["best"],r["source"]))
    for i, c in enumerate(m["comments"], 1):
        db.execute("INSERT INTO source_comments(snapshot_id,source_id,position,body) VALUES (%s,%s,%s,%s)",
                   (sid,c["source_id"],i,c["text"]))
    return sid


def reconcile(db, wid, sid, version, m):
    """Compare every stored field, including ordinals, with the input before commit."""
    s = m["source"]
    header = db.execute("""SELECT site,subject_id,work_id,version_no,url,retrieved_at,time_source,method,
        sha256,byte_count,title,year,summary FROM works JOIN source_snapshots USING(work_id)
        WHERE snapshot_id=%s""", (sid,)).fetchone()
    expected = (s["site"],s["subject_id"],wid,version,s["url"],datetime.fromisoformat(s["retrieved_at"]),
                s["time_source"],s["method"],s["sha256"],s["bytes"],m["title"],m["year"],m["summary"])
    require(header, "missing snapshot")
    for col, actual, wanted in zip(("site subject_id work_id version_no url retrieved_at time_source "
                                    "method sha256 bytes title year summary").split(), header, expected, strict=True):
        require(actual == wanted, col + " mismatch")

    def check(field, statement, wanted):
        values = db.execute(statement + " WHERE snapshot_id=%s ORDER BY position", (sid,)).fetchall()
        require(len(values) == len(wanted), f"{field} count {len(values)} vs {len(wanted)}")
        for n, (row, item) in enumerate(zip(values, wanted), 1):
            require(row[0] == n, f"{field} position {n}")
            require(row[1:] == item, f"{field} value {n}")

    check("releases", "SELECT position,release_date,label,kind FROM work_releases",
          [(date.fromisoformat(x["date"]),x["label"],x["kind"]) for x in m["releases"]])
    check("directors", "SELECT position,name FROM work_directors JOIN directors USING(director_id)",
          [(x,) for x in m["directors"]])
    check("genres", "SELECT position,name FROM work_tags JOIN tags USING(tag_id)", [(x,) for x in m["genres"]])
    check("comments", "SELECT position,source_id,body FROM source_comments",
          [(c["source_id"],c["text"]) for c in m["comments"]])
    r = m["rating"]
    require(db.execute("SELECT value,worst,best,locator FROM source_ratings WHERE snapshot_id=%s",
                       (sid,)).fetchall() == [(r["value"],r["worst"],r["best"],r["source"])], "rating mismatch")


def counts(db):
    return tuple(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in SOURCE_TABLES)


def load_batch(db, movies, *, initial=False):
    audit = []
    with db.transaction():
        # Serialize importers including tag creation. Business reads remain available.
        db.execute("SELECT pg_advisory_xact_lock(60406)")
        before = counts(db)
        for m in movies:
            s = m["source"]
            key = (s["site"], s["subject_id"])
            try:
                validate(m)
                db.execute("""INSERT INTO works(site,subject_id)
                    SELECT %s,%s WHERE NOT EXISTS (SELECT 1 FROM works WHERE site=%s AND subject_id=%s)
                    ON CONFLICT (site,subject_id) DO NOTHING""", key + key)
                wid = db.execute("SELECT work_id FROM works WHERE site=%s AND subject_id=%s FOR UPDATE",
                                 key).fetchone()[0]
                match = db.execute("SELECT snapshot_id,version_no FROM source_snapshots WHERE work_id=%s AND sha256=%s",
                                   (wid,s["sha256"])).fetchone()
                if match:
                    sid, version = match
                else:
                    version = db.execute("SELECT coalesce(max(version_no),0)+1 FROM source_snapshots WHERE work_id=%s",
                                         (wid,)).fetchone()[0]
                    sid = insert_snapshot(db, wid, version, m)
                reconcile(db, wid, sid, version, m)
                audit.append((s["subject_id"],wid,sid,version,"reuse" if match else "new",len(m["releases"]),
                              len(m["directors"]),len(m["genres"]),m["rating"]["value"],len(m["comments"])))
            except (KeyError, TypeError, ValueError, psycopg.Error) as exc:
                reason = exc.sqlstate if isinstance(exc, psycopg.Error) else str(exc)
                raise ImportMismatch(f"{key} {reason}") from exc
        after = counts(db)
        if initial:
            require(after == BASELINE, f"initial totals {after}")
        if all(row[4] == "reuse" for row in audit):
            require(before == after, "replay changed totals")
    return before, after, audit


def main():
    from app.settings import connect
    with connect("real", "loader") as db:
        before, after, rows = load_batch(db, frozen_movies(), initial=True)
    print("db=douban_real", *SOURCE_TABLES)
    print("before", *before)
    print("after", *after)
    print("subject work snapshot version action releases credits tags score comments")
    for row in rows:
        print(*row, "fields=OK")
    print("COMMIT", len(rows), "new", sum(r[4] == "new" for r in rows))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT))
    main()
