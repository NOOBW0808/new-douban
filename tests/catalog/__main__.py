"""Run after tests.fixtures reset p07. Restore the same profile on exit."""
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient

from app.catalog import router
from app.db import lock_accounts
from app.main import create_app
from app.settings import connect
from scripts.import_data import insert_snapshot, load_batch
from tests.fixtures import check, reset
from tests.import_check import movie


def get(client, path, **params):
    response = client.get("/api/" + path, params=params)
    assert response.status_code == 200, response.text
    data = response.json()
    print("GET", path, repr(params), response.status_code, data)
    return data


def page(client, expected, total=None, **params):
    data = get(client, "works", **params)
    assert set(data) == {"items", "limit", "offset", "total"}
    assert data["limit"] == params.get("limit", 20) and data["offset"] == params.get("offset", 0)
    assert data["total"] == (len(expected) if total is None else total)
    assert [item["work_id"] for item in data["items"]] == expected
    assert all(set(item) == {"work_id", "title", "year"} for item in data["items"])
    return data["items"]


def baseline(client):
    assert page(client, [1, 2]) == [
        dict(work_id=1, title="测试 X", year=2026), dict(work_id=2, title="测试 Y", year=2026)]
    assert get(client, "tags") == {"items": [dict(tag_id=2, name="乙类"), dict(tag_id=1, name="甲类")]}
    page(client, [1, 2], q="　\t ")
    page(client, [1], q=" x ")
    page(client, [], q="未收录")
    page(client, [1], tag_id=1)
    page(client, [1, 2], tag_id=2)
    page(client, [1], tag_id=[1, 2])
    page(client, [1], tag_id=[1, 2, 1])
    page(client, [], tag_id=[1, 2, 1, 999])
    page(client, [], q="测试", tag_id=[1, 1, 999])
    page(client, [], q="y", tag_id=1)
    page(client, [], tag_id=2**63 - 1)
    page(client, [1], q="测试", tag_id=[1, 2], limit=1, offset=0, total=1)
    page(client, [], q="测试", tag_id=[1, 2], limit=1, offset=1, total=1)
    page(client, [], limit=100, offset=2, total=2)
    x, y = get(client, "works/1"), get(client, "works/2")
    assert set(x) == set("work_id title year version_no summary releases directors tags "
                         "site subject_id sources stats reviews".split())
    assert (x["site"], x["subject_id"], x["summary"]) == ("douban_movie", "9001", "合成数据")
    assert x["tags"] == [dict(tag_id=1, name="甲类"), dict(tag_id=2, name="乙类")]
    assert x["stats"] == dict(work_id=1, rating_count=0, star_sum=0, avg_stars=None,
                              display_stars=None, star_1=0, star_2=0, star_3=0, star_4=0, star_5=0)
    assert y["reviews"] == []
    assert y["stats"] == dict(work_id=2, rating_count=2, star_sum=8, avg_stars="4.0000000000000000",
                              display_stars="4.0", star_1=0, star_2=0, star_3=1, star_4=0, star_5=1)
    reviews = x["reviews"]
    assert sorted((r["review_id"], r["user_id"], r["nickname"], r["body"], r["like_count"])
                  for r in reviews) == [(1, 2, "乙", "乙评 X 一", 0),
                                         (2, 2, "乙", "乙评 X 二", 0), (3, 3, "丙", "丙评 X", 0)]
    for r in reviews:
        assert set(r) == set("review_id user_id work_id nickname body publication_seq "
                             "created_at updated_at is_demo like_count".split())
        assert r["work_id"] == 1 and r["publication_seq"] == r["review_id"] + 2
        assert r["created_at"] == r["updated_at"]
        assert datetime.fromisoformat(r["created_at"]).utcoffset() == timedelta(0)
    ordering = [(datetime.fromisoformat(r["created_at"]), -r["review_id"]) for r in reviews]
    assert ordering == sorted(ordering, reverse=True)
    print("PASS T3-A baseline, T3-B filters and pagination, T3-C detail")
    return y["stats"]


def errors(client):
    for path, field in (
        ("works/0", "work_id"), ("works/1.0", "work_id"), ("works/9223372036854775808", "work_id"),
        ("works?tag_id=", "tag_id"), ("works?tag_id=1&tag_id=-1", "tag_id"),
        ("works?tag_id=9223372036854775808", "tag_id"), ("works?offset=-1", "offset"),
        ("works?limit=0", "limit"), ("works?limit=101", "limit"), ("works?limit=1.0", "limit"),
        ("works?limit=1&limit=1", "limit"), ("works?q=x&q=y", "q"), ("works?q=%00", "q"),
        ("tags?limit=1", "limit"), ("works/1?q=x", "q"), ("works?extra=1", "extra"),
        ("works/999", "work_id"), ("works", None),
    ):
        status = 404 if path == "works/999" else 422
        response = client.request("GET", "/api/" + path, content=b"{}" if field is None else None)
        print("GET", path, "body={}" if field is None else "", response.status_code, response.json())
        assert response.status_code == status
        error = response.json()["error"]
        assert error["field"] == field and error["message"]
        assert error["code"] == ("NOT_FOUND" if status == 404 else "INVALID_INPUT")
    print("PASS T3-D invalid input and missing resource")


def versions(client, original_stats):
    y = movie(9002, "新版 Y")
    y["source"]["retrieved_at"] = "2025-01-01T00:00:00+00:00"
    y["genres"] = ["丙类", "乙类", "丁类"]
    y["directors"] = ["导演甲", "导演乙"]
    y["releases"].append(dict(date="2025-12-01", label="第二条", kind="首映"))
    y["rating"]["value"] = Decimal("8.5")
    y["comments"][0]["text"] = "新版第一条"
    x = movie(9001, "新版 X")
    x["genres"] = ["乙类"]
    with connect("p07", "owner") as db:
        load_batch(db, [y, x])
        # Force an incomplete higher version outside the normal import protocol.
        broken = movie(9002, "未完成")
        broken["comments"] = []
        with db.transaction():
            insert_snapshot(db, 2, 3, broken)
    page(client, [], q="测试")
    page(client, [], q="未完成")
    page(client, [], tag_id=1)
    page(client, [], tag_id=[1, 2])
    assert [t["tag_id"] for t in get(client, "tags")["items"]] == [4, 3, 2]
    assert page(client, [2], q="新", tag_id=[3, 4])[0]["title"] == "新版 Y"
    detail = get(client, "works/2")
    assert detail["stats"] == original_stats
    assert (detail["title"], detail["version_no"]) == ("新版 Y", 2)
    assert [t["name"] for t in detail["tags"]] == y["genres"]
    assert [d["name"] for d in detail["directors"]] == y["directors"]
    assert detail["releases"] == [dict(release_date=r["date"], label=r["label"], kind=r["kind"])
                                  for r in y["releases"]]
    sources = detail["sources"]
    assert [s["version_no"] for s in sources] == [1, 2]
    for s, expected in zip(sources, [movie(9002, "测试 Y"), y]):
        assert set(s) == set("snapshot_id version_no url retrieved_at time_source method "
                             "reference_rating comments".split())
        for field in ("url", "retrieved_at", "time_source", "method"):
            assert s[field] == expected["source"][field]
        assert s["reference_rating"] == dict(value=float(expected["rating"]["value"]), best=10, worst=2)
        assert s["comments"] == [dict(source_id=c["source_id"], body=c["text"]) for c in expected["comments"]]
    print("PASS T3-E versions, partial version excluded, all positions and sources")

    with connect("p07") as db, db.transaction():
        lock_accounts(db, 2, 3)
        db.execute("INSERT INTO reviews(user_id,work_id,body) VALUES (2,2,'a'),(2,2,'b'),(3,2,'c')")
        db.execute("INSERT INTO review_likes(user_id,review_id) VALUES (1,4),(3,4),(1,5),(1,1)")
        votes = db.execute("SELECT user_id, stars FROM ratings WHERE work_id=2 ORDER BY user_id").fetchall()
        assert votes == [(1, 5), (2, 3)]
    updated = get(client, "works/2")
    assert updated["stats"] == original_stats
    assert sorted((r["review_id"], r["body"], r["like_count"]) for r in updated["reviews"]) == [
        (4, "a", 2), (5, "b", 1), (6, "c", 0)]
    print("PASS T3-F independent aggregation, raw votes", votes, "stats", updated["stats"])


def search(client):
    titles = ["A Film", "Film Z", "Film", "Film A", "Film", "100%", "a_b", "a\\b", "Café", "Cafe\u0301"]
    with connect("p07", "owner") as db:
        load_batch(db, [movie(9100 + i, title) for i, title in enumerate(titles)])
    page(client, [5, 7, 6, 4, 3], q=" fILM　")
    page(client, [6, 4], q="film", limit=2, offset=2, total=5)
    page(client, [8], q="%")
    page(client, [9], q="_")
    page(client, [10], q="\\")
    page(client, [12, 11], q=" Cafe\u0301\t")
    with connect("p07", "owner") as db:
        load_batch(db, [movie(9200 + i, t) for i, t in enumerate(("银河", "河银", "银银河", "银光河"))])
    page(client, [13, 15], q="银河")
    page(client, [15], q="银银")
    page(client, [14], q="河银")
    print("PASS T3-G ranking, same-title ties, literal symbols and NFC")


def main():
    check("p07")
    try:
        with TestClient(create_app(router, profile="p07")) as client:
            stats = baseline(client)
            errors(client)
            versions(client, stats)
            search(client)
    finally:
        reset("p07")
        check("p07")
    print("PASS P07 T3-A through T3-G, guest only. Restored douban_p07.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
