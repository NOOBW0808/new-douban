"""R5 page boundaries, precise ties, empty sets and presentation rounding."""
from decimal import Decimal

from app.db import lock_accounts
from app.ratings import _RANKINGS
from app.settings import connect
from scripts.import_data import load_batch
from tests.fixtures import check, reset
from tests.import_check import movie
from . import client, X

BOARD = "/api/rankings"


def get(browser, path, expected=200, **kwargs):
    result = browser.request("GET", path, **kwargs)
    print(path, result.status_code, result.text)
    assert result.status_code == expected
    return result.json()


def setup_board():
    with connect("p09", "owner") as db, db.transaction():
        load_batch(db, [movie(i + 9000, f"榜单 {i}") for i in range(3, 8)])
        load_batch(db, [movie(9003, "榜单 3 新版")])
        # Local synthetic voters. Reuse one fixture hash solely as a valid stored format.
        db.execute("""INSERT INTO users(username,nickname,password_hash)
                      SELECT 'voter'||i,'测试'||i,password_hash
                      FROM users CROSS JOIN generate_series(4,25) i WHERE user_id=1""")
        lock_accounts(db, *range(1, 26))
        for work_id, n, high in ((1, 5, 4), (3, 10, 8), (4, 5, 3), (5, 25, 1),
                                 (6, 20, 1), (7, 5, 4)):
            db.execute("""INSERT INTO ratings(user_id,work_id,stars)
                          SELECT i,%s,CASE WHEN i<=%s THEN 5 ELSE 4 END
                          FROM generate_series(1,%s) i""", (work_id, high, n))


def run(browser):
    zero = get(browser, X + "/stats")
    assert zero == dict(work_id=1, rating_count=0, star_sum=0, avg_stars=None,
                        display_stars=None, star_1=0, star_2=0, star_3=0, star_4=0, star_5=0)
    assert get(browser, "/api/works/999/stats", 404)["error"]["code"] == "NOT_FOUND"
    for path in ("?limit=0", "?limit=101", "?limit=2&limit=2", "?offset=-1",
                 "?offset=2.0", "?offset=9223372036854775808", "?stars=5"):
        assert get(browser, BOARD + path, 422)["error"]["code"] == "INVALID_INPUT"
    get(browser, BOARD, 422, json={})
    get(browser, X + "/stats?limit=1", 422)
    get(browser, "/api/works/0/stats", 422)

    # Neighbouring fractions round to the same numeric average. The smaller
    # denominator has the higher mean, so a rounded tie would reverse them.
    with connect("p09", "owner") as db, db.transaction(force_rollback=True):
        db.execute("CREATE TEMP TABLE work_rating_stats AS SELECT * FROM public.work_rating_stats")
        db.execute("""UPDATE pg_temp.work_rating_stats SET
            rating_count=9000000000000000000::bigint + work_id,
            star_sum=9000000000000000001::bigint + work_id""")
        db.execute("SET LOCAL search_path=pg_temp,pg_catalog,public")
        assert [(r[0], r[-1]) for r in db.execute(_RANKINGS, (2, 0))] == [(1, 1), (2, 2)]
        print("PASS distinct means near bigint limit")

    setup_board()
    page = get(browser, BOARD)
    assert page["total"] == 7 and page["limit"] == 20 and page["offset"] == 0
    cards = page["items"]
    # 48/10 beats 24/5 on votes. The two 24/5 works straddle a page boundary.
    expected = [(3, 1, "4.8", "4.8"), (1, 2, "4.8", "4.8"), (7, 2, "4.8", "4.8"),
                (4, 4, "4.6", "4.6"), (6, 5, "4.05", "4.1"),
                (5, 6, "4.04", "4.0"), (2, 7, "4", "4.0")]
    assert len(cards) == len(expected)
    for item, (key, rank, raw, shown) in zip(cards, expected):
        assert item["work"]["work_id"] == item["stats"]["work_id"] == key
        assert item["rank_no"] == rank and item["stats"]["display_stars"] == shown
        assert Decimal(item["stats"]["avg_stars"]) == Decimal(raw)
    assert cards[0]["work"] == dict(work_id=3, title="榜单 3 新版", year=2026)
    assert [item["stats"]["rating_count"] for item in cards[:3]] == [10, 5, 5]
    for offset in range(0, len(cards), 2):
        assert get(browser, BOARD + f"?limit=2&offset={offset}") == dict(
            limit=2, offset=offset, total=7, items=cards[offset:offset+2])
    for offset in (0, 1, 2, 7, 9223372036854775807):
        assert get(browser, BOARD + f"?limit=1&offset={offset}") == dict(
            limit=1, offset=offset, total=7, items=cards[offset:offset+1])
    with connect("p09") as db, db.transaction():
        lock_accounts(db, *range(1, 26))
        db.execute("DELETE FROM ratings")
    assert get(browser, BOARD) == dict(items=[], total=0, limit=20, offset=0)


if __name__ == "__main__":
    check("p09")
    try:
        with client() as browser:
            run(browser)
    finally:
        reset("p09")
        check("p09")
    print("PASS P09 R5 rankings and stats")
