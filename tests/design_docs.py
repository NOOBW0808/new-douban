"""Check the published dictionary, diagram and query examples in a disposable cluster."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import psycopg

from scripts.import_data import frozen_movies, load_batch
from scripts.seed_demo import seed_demo
from tests.sql.run import run_cluster

DOCS = Path(__file__).resolve().parents[1] / "docs"


def compare(label, written, actual):
    if written != actual:
        raise AssertionError(f"{label}: documented only {written - actual}, database only {actual - written}")


def check_dictionary(db, text):
    section = text.split("## 四、")[1].split("## 五、")[0]
    columns, primary, refs = set(), set(), set()
    for chunk in re.split(r"^### \d+\. ", section, flags=re.M)[1:]:
        table = chunk.split("`")[1]
        key = re.search(r"主键 `\(([^)]+)\)`", chunk)[1].replace(" ", "")
        primary.add((table, key))
        fields = [line for line in chunk.splitlines() if line.startswith("| `")]
        for number, line in enumerate(fields, 1):
            name, kind, nullable, source, ref, _ = [x.strip() for x in line.strip("|").split("|")]
            name = name.strip("`")
            # BEFORE INSERT triggers supply values independently of column defaults.
            default = source.split("，")[0]
            if default.startswith("stamp_content "):
                default = "无"
            columns.add((table, number, name, kind, nullable, default))
            if ref != "—":
                parent, action = ref.split()
                refs.add((f"{table}.{name}", parent.strip("`"), action))

    actual = set(db.execute("""
        SELECT table_name, ordinal_position, column_name,
               CASE data_type WHEN 'timestamp with time zone' THEN 'timestamptz' ELSE data_type END,
               CASE is_nullable WHEN 'NO' THEN '否' ELSE '是' END,
               CASE WHEN is_identity='YES' THEN '自增'
                    WHEN column_default='clock_timestamp()' THEN '默认当前时刻'
                    WHEN column_default='false' THEN 'false'
                    WHEN column_default=$$''::text$$ THEN '空串'
                    ELSE coalesce(column_default, '无') END
        FROM information_schema.columns JOIN information_schema.tables
        USING (table_catalog, table_schema, table_name)
        WHERE table_schema='public' AND table_type='BASE TABLE'
    """))
    compare("fields", columns, actual)
    compare("primary keys", primary, set(db.execute("""
        SELECT c.relname, string_agg(a.attname, ',' ORDER BY k.ord)
        FROM pg_constraint p JOIN pg_class c ON c.oid=p.conrelid
        CROSS JOIN LATERAL unnest(p.conkey) WITH ORDINALITY k(num,ord)
        JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum=k.num
        WHERE p.contype='p' AND p.connamespace='public'::regnamespace GROUP BY c.relname
    """)))
    compare("foreign keys", refs, set(db.execute("""
        SELECT p.conrelid::regclass::text || '.' || a.attname,
               p.confrelid::regclass::text || '.' || b.attname,
               CASE p.confdeltype WHEN 'c' THEN '级联' WHEN 'r' THEN '限制' END
        FROM pg_constraint p JOIN pg_attribute a ON a.attrelid=p.conrelid AND a.attnum=p.conkey[1]
        JOIN pg_attribute b ON b.attrelid=p.confrelid AND b.attnum=p.confkey[1]
        WHERE p.contype='f' AND p.connamespace='public'::regnamespace
    """)))
    svg = ElementTree.parse(DOCS / "diagrams/er.svg")
    edges = svg.findall(".//{*}polyline")
    colors = {"#8d4376": "级联", "#446680": "限制"}
    assert len(edges) == len(refs)
    compare("diagram", {(e.get("data-fk"), e.get("data-target"), colors[e.get("stroke")])
                        for e in edges}, refs)
    section = text.split("## 六、")[1].split("## 七、")[0]
    names = set(re.findall(r"^\| `(\w+)` \|", section, re.M))
    indexes = db.execute("""
        SELECT i.relname, coalesce(c.contype::text, 'explicit')
        FROM pg_index x JOIN pg_class i ON x.indexrelid=i.oid
        LEFT JOIN pg_constraint c ON c.conindid=i.oid AND c.contype IN ('p','u')
        WHERE i.relnamespace='public'::regnamespace
    """).fetchall()
    compare("index names", names, {n for n, k in indexes if k == 'explicit'})
    assert sum(k == 'u' for _, k in indexes) == 9 and len(indexes) == 39
    print("PASS dictionary", len(columns), "columns", len(primary), "PK", len(refs),
          "FK including SVG", len(names), "explicit indexes", len(indexes), "total")


def check_queries(db, text):
    section = text.split("## 八、")[1].split("## 九、")[0]
    params = {k: v.strip("'") for k, v in re.findall(r"^\\set (\w+) (.*)$", section, re.M)}
    groups = re.findall(r"^```sql\n(.*?)^```", section, re.M | re.S)
    # The five examples contain plain SELECTs with psql :'name' literals.
    # Bind their values through psycopg without executing any psql meta-commands.
    expected = [
        [1],                         # Q1 literal search
        [1, 1, 2],                   # Q2 movie, source version, reviews
        [1, 40, 40, 1, 1, 1, 1],    # Q3 personal records, list items, social links
        [2, 1, 20],                  # Q4 raw votes, statistics, first page
        [20],                        # Q5 latest publications
    ]
    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    for i, (group, counts) in enumerate(zip(groups, expected, strict=True), 1):
        sizes = []
        for sql in group.strip().removesuffix(";").split(";"):
            query = re.sub(r":'(\w+)'", r"%(\1)s", sql)
            rows = db.execute(query, params).fetchall()
            sizes.append(len(rows))
            if i == 1:
                assert "比尔" in rows[0][1]
        assert sizes == counts, (i, sizes, counts)
        print(f"PASS Q{i} rows", sizes)


def verify(env, database):
    text = (DOCS / "database-design.md").read_text(encoding="utf-8")
    with psycopg.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                         password=env["PGPASSWORD"], dbname=database, autocommit=True) as db:
        check_dictionary(db, text)
        movies = frozen_movies()
        _, first, _ = load_batch(db, movies, initial=True)
        _, second, replay = load_batch(db, movies)
        assert first == second and all(row[4] == 'reuse' for row in replay)
        empty = db.execute("""SELECT count(*) FROM work_rating_stats
                              WHERE rating_count=0 AND avg_stars IS NULL""").fetchone()
        assert empty == (40,)
        added = seed_demo(db)
        assert added == {"users": 2, "ratings": 80, "reviews": 80}
        assert db.execute("SELECT count(*) FROM work_rating_stats WHERE rating_count=2").fetchone() == (40,)
        print("PASS source counts", first, "reused", len(replay), "demo", added)
        # Exercise both directions, a nonempty playlist and a status on the temporary data.
        db.execute("""INSERT INTO follows(follower_id,followed_id) VALUES(1,2),(2,1);
                      INSERT INTO playlists(owner_id,name) VALUES(1,'复核');
                      INSERT INTO list_items(playlist_id,work_id) VALUES(1,1);
                      INSERT INTO work_statuses(user_id,work_id,status) VALUES(1,1,'看过')""")
        with db.transaction():
            check_queries(db, text)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    with TemporaryDirectory(prefix="newdouban-design-") as folder:
        run_cluster(Path(folder), [], verify)
    print("PASS database design checks, temporary cluster removed")
