"""Run after python -B -X utf8 -m tests.fixtures reset p10."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier

import psycopg
from fastapi.testclient import TestClient

from app.auth import router as auth_router
from app.catalog import router as catalog_router
from app.community import router
from app.main import create_app
from app.settings import connect
from tests.fixtures import check, password_for

app = create_app(auth_router, catalog_router, router, profile="p10")
PLAY = "/api/playlists"
LIKE = "/api/reviews/1/likes"
LABEL = dict(name="重看", description="周末\n第二场")
X = dict(work_id=1, recommendation="适合周末")
Y = dict(work_id=2, recommendation="仅本单收录")
OTHER = dict(work_id=1, recommendation="值得重看")


def snapshot(db):
    # Read from an independent connection after each HTTP transaction.
    return {table: db.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
            for table in ("playlists", "list_items", "review_likes", "works", "source_comments",
                          "reviews", "ratings", "work_statuses")}


def login(client, username):
    result = client.post("/api/sessions", json=dict(
        username=username, password=password_for("p10", username)))
    assert result.status_code == 201
    assert result.json()["account"]["username"] == username


def ok(client, method, path, status=200, **kwargs):
    response = client.request(method, path, **kwargs)
    assert response.status_code == status, (method, path, response.status_code, response.text)
    if status == 204:
        assert not response.content
        return
    return response.json()


def reject(db, client, method, path, status, code, **kwargs):
    before = snapshot(db)
    response = client.request(method, path, **kwargs)
    assert response.status_code == status, (method, path, response.status_code)
    error = response.json()["error"]
    assert set(error) == {"code", "message", "field"} and error["code"] == code
    assert snapshot(db) == before
    print("REJECT", method, path, status, code, "field", error["field"], "8 tables unchanged")


def item(pid, data):
    work = data["work_id"]
    return dict(playlist_id=pid, **data, work=dict(work_id=work, title="测试 " + "XY"[work-1], year=2026))


def playlists(db, guest, a, b):
    assert ok(guest, "GET", "/api/users/2/playlists") == {"items": []}
    reject(db, guest, "GET", "/api/users/99/playlists", 404, "NOT_FOUND")
    ok(a, "DELETE", PLAY+"/1", 204)  # Make Y exclusive to the new first playlist.
    first = ok(a, "POST", PLAY, 201, json=dict(name=" 重看 ", description=" 周末\n第二场　"))
    second = ok(b, "POST", PLAY, 201, json=LABEL)
    reject(db, a, "POST", PLAY, 409, "PLAYLIST_NAME_TAKEN", json=LABEL)
    for row, owner, key in [(first,1,2), (second,2,3)]:
        created = datetime.fromisoformat(row["created_at"])
        assert created.utcoffset() == timedelta(0)
        assert row == dict(**LABEL, owner_id=owner, playlist_id=key, created_at=row["created_at"])
        assert db.execute("SELECT * FROM playlists WHERE playlist_id=%s", (key,)).fetchone() == (
            key, owner, LABEL["name"], LABEL["description"], created)
    p, q = PLAY+"/2", PLAY+"/3"
    assert ok(guest, "GET", p) == dict(playlist=first, items=[])
    for reader in (a,b,guest):
        assert ok(reader, "GET", "/api/users/1/playlists") == {"items": [first]}
        assert ok(reader, "GET", "/api/users/2/playlists") == {"items": [second]}
    print("PASS T7a-1 empty, UTC, normalized text, same name, different owners, same owner rejected")
    reject(db, b, "POST", p+"/items", 403, "FORBIDDEN", json=X)
    reject(db, a, "POST", p+"/items", 404, "NOT_FOUND", json=dict(X,work_id=99))
    for client, path, key, data in [(a,p,2,Y), (a,p,2,X), (b,q,3,OTHER)]:
        body = dict(data, recommendation=" "+data["recommendation"]+" ")
        assert ok(client, "POST", path+"/items", 201, json=body) == item(key,data)
    reject(db, a, "POST", p+"/items", 409, "ITEM_EXISTS", json=OTHER)
    reject(db, b, "DELETE", p+"/items/1", 403, "FORBIDDEN")
    reject(db, b, "DELETE", p, 403, "FORBIDDEN")
    for reader in (guest,a,b):
        assert ok(reader, "GET", p) == dict(playlist=first, items=[item(2,X),item(2,Y)])
        assert ok(reader, "GET", q) == dict(playlist=second, items=[item(3,OTHER)])
    print("PASS T7a-2", snapshot(db)["list_items"], "GET sorted cards for guest and both owners")
    before = snapshot(db)
    ok(a, "DELETE", p+"/items/1", 204)
    before["list_items"].remove((2,1,X["recommendation"]))
    assert snapshot(db) == before
    reject(db, a, "DELETE", p+"/items/1", 404, "NOT_FOUND")
    assert ok(b, "GET", p)["items"] == [item(2,Y)]
    changed = dict(X, recommendation="再加新语")
    assert ok(a, "POST", p+"/items", 201, json=changed) == item(2,changed)
    ok(a, "DELETE", p, 204)
    before["playlists"] = [row for row in before["playlists"] if row[0] != 2]
    before["list_items"] = [(3,1,OTHER["recommendation"])]
    assert snapshot(db) == before
    assert ok(a, "GET", q) == dict(playlist=second, items=[item(3,OTHER)])
    assert ok(a, "GET", "/api/users/1/playlists") == {"items": []}
    for method in ("GET","DELETE"):
        reject(db, a, method, p, 404, "NOT_FOUND")
    reject(db, a, "POST", p+"/items", 404, "NOT_FOUND", json=X)
    for key in (1,2):
        assert ok(guest, "GET", f"/api/works/{key}")["work_id"] == key
    print("PASS T7a-3 after remove/re-add/delete", before["list_items"], "works=[1,2]")


def counts(db, guest, expected):
    detail = ok(guest, "GET", "/api/works/1")
    assert {r["review_id"]:r["like_count"] for r in detail["reviews"]} == expected
    for key, count in expected.items():
        assert ok(guest, "GET", f"/api/reviews/{key}/likes") == dict(review_id=key, like_count=count)
        assert db.execute("SELECT count(*) FROM review_likes WHERE review_id=%s", (key,)).fetchone() == (count,)
    print("T7b DB = public counts = catalog", expected)


def likes(db, guest, a, b, c):
    counts(db, guest, {1:0,2:0,3:0})
    reject(db, b, "POST", LIKE, 403, "FORBIDDEN")
    source = ok(guest, "GET", "/api/works/1")["sources"][0]
    assert [s["source_id"] for s in source["comments"]] == list("12345")
    assert all("review_id" not in s for s in source["comments"])
    reject(db, a, "POST", LIKE, 422, "INVALID_INPUT", json=dict(snapshot_id=source["snapshot_id"],source_id="1"))
    reject(db, a, "POST", "/api/reviews/1:1/likes", 422, "INVALID_INPUT")
    for method, suffix in [("POST",""),("GET",""),("DELETE","/me")]:
        reject(db, a, method, "/api/reviews/5/likes"+suffix, 404, "NOT_FOUND")
    assert ok(a,"POST",LIKE,201) == dict(review_id=1,like_count=1,liked=True)
    counts(db, guest, {1:1,2:0,3:0})
    reject(db,a,"POST",LIKE,409,"LIKE_EXISTS")
    counts(db, guest, {1:1,2:0,3:0})
    for _ in range(2):
        assert ok(a,"DELETE",LIKE+"/me") == dict(review_id=1,like_count=0,liked=False)
    counts(db, guest, {1:0,2:0,3:0})
    print("PASS T7b-1 0 -> 1 -> 1 -> 0, repeat unlike=0")
    assert ok(c,"POST",LIKE,201) == dict(review_id=1,like_count=1,liked=True)
    assert ok(a,"POST",LIKE,201) == dict(review_id=1,like_count=2,liked=True)
    assert ok(a,"POST","/api/reviews/2/likes",201) == dict(review_id=2,like_count=1,liked=True)
    counts(db, guest, {1:2,2:1,3:0})
    for _ in range(2):
        assert ok(a,"DELETE",LIKE+"/me") == dict(review_id=1,like_count=1,liked=False)
    counts(db, guest, {1:1,2:1,3:0})
    assert snapshot(db)["review_likes"] == [(1,2),(3,1)]
    print("PASS T7b-2 remaining likes", snapshot(db)["review_likes"])


def validation(db, guest, a):
    for method, path, body in [
        ("POST",PLAY,LABEL), ("POST",PLAY+"/1/items",X),
        ("DELETE",PLAY+"/1/items/2",None), ("DELETE",PLAY+"/1",None),
        ("POST",LIKE,None), ("DELETE",LIKE+"/me",None),
    ]:
        reject(db, guest, method, path, 401, "AUTH_REQUIRED", json=body)
        reject(db, a, method, path, 403, "FORBIDDEN", json=body, headers={"Origin":"https://example.invalid"})
    for bad in (True, 0, -1, 2**63, None, "1", 1.0):
        reject(db,a,"POST",PLAY+"/1/items",422,"INVALID_INPUT",json=dict(X,work_id=bad))
    for data in [dict(description="x"),dict(LABEL,owner_id=2),dict(LABEL,name="　"),
                 dict(LABEL,description="\0"),dict(LABEL,description=False)]:
        reject(db,a,"POST",PLAY,422,"INVALID_INPUT",json=data)
    reject(db,a,"POST",PLAY+"/1/items",422,"INVALID_INPUT",json=dict(X,recommendation=False))
    reject(db,a,"POST",PLAY,422,"INVALID_INPUT",headers={"Content-Type":"application/json"},
           content='{"name":"A","name":"B","description":"C"}')
    reject(db,a,"POST",LIKE+"?user_id=2",422,"INVALID_INPUT")
    reject(db,a,"DELETE",LIKE+"/me",422,"INVALID_INPUT",json=dict(user_id=2))
    reject(db,a,"GET",PLAY+"/1",422,"INVALID_INPUT",content="{}")
    for bad in ("0","-1","1.0","１２","9223372036854775808"):
        reject(db,a,"GET",PLAY+"/"+bad,422,"INVALID_INPUT")
    print("PASS T5 inputs, guest and cross-origin writes")


def constraints(db):
    for sql, state, name in [
        ("INSERT INTO list_items VALUES (3,1,'改写')","23505","list_items_pkey"),
        ("INSERT INTO review_likes VALUES (3,1)","23505","review_likes_pkey"),
        ("INSERT INTO list_items VALUES (3,2,'　')","23514","list_items_recommendation_check"),
        ("INSERT INTO list_items VALUES (3,99,'缺片')","23503","list_items_work_id_fkey"),
        ("INSERT INTO review_likes VALUES (1,5)","23503","review_likes_review_id_fkey"),
    ]:
        before = snapshot(db)
        try:
            with db.transaction():
                db.execute(sql)
                raise AssertionError("Invalid SQL was accepted")
        except psycopg.Error as error:
            assert (error.sqlstate, error.diag.constraint_name) == (state,name)
            print("PASS T5 SQL", sql, error.sqlstate, error.diag.constraint_name)
        assert snapshot(db) == before


def concurrent(db, a, b):
    def race(client, username, path, data, code):
        gate = Barrier(2)

        def post(reader):
            gate.wait(timeout=5)
            return reader.post(path, json=data)

        with TestClient(app) as other, ThreadPoolExecutor(2) as pool:
            login(other,username)
            responses = sorted(pool.map(post,[client,other]), key=lambda r:r.status_code)
            assert [r.status_code for r in responses] == [201,409]
            assert responses[1].json()["error"]["code"] == code
            print("PASS T5 simultaneous requests",path,201,409,code)

    race(b,"yi",PLAY+"/3/items",Y,"ITEM_EXISTS")
    race(a,"jia",LIKE,None,"LIKE_EXISTS")
    assert snapshot(db)["list_items"] == [(3,1,OTHER["recommendation"]),(3,2,Y["recommendation"])]
    assert snapshot(db)["review_likes"] == [(1,1),(1,2),(3,1)]


def main():
    assert app.state.profile == "p10"
    check("p10")
    with (connect("p10") as db, TestClient(app) as guest, TestClient(app) as a,
          TestClient(app) as b, TestClient(app) as c):
        assert db.info.dbname == "douban_p10"
        print("database",db.info.dbname,"server",db.info.server_version,"role",db.info.user)
        for client, name in [(a,"jia"),(b,"yi"),(c,"bing")]:
            login(client,name)
        validation(db,guest,a)
        playlists(db,guest,a,b)
        likes(db,guest,a,b,c)
        constraints(db)
        concurrent(db,a,b)
        counts(db,guest,{1:2,2:1,3:0})
        ok(a,"DELETE","/api/sessions/current",204)
        reject(db,a,"POST",PLAY,401,"AUTH_REQUIRED",json=LABEL)
        reject(db,a,"DELETE",LIKE+"/me",401,"AUTH_REQUIRED")
        print("PASS P10 T7a T7b T5")


if __name__ == "__main__":
    main()
