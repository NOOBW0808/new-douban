"""R6–R7. Only the application factory supplies the /api prefix."""
from fastapi import APIRouter, Depends, Request, Response
from psycopg.rows import dict_row

from app.auth import require_user
from app.catalog.queries import LATEST
from app.db import transaction
from app.errors import ApiError
from .inputs import (description_body, identifier, item_body, no_body, no_query,
                     playlist_body, recommendation_body)

router = APIRouter(dependencies=[Depends(no_query)])
_empty = [Depends(no_body)]


def _missing(resource):
    return ApiError(404, "NOT_FOUND", f"{resource}不存在")


def _lock_playlist(db, playlist_id, actor):
    row = db.execute("SELECT owner_id FROM playlists WHERE playlist_id = %s FOR UPDATE",
                     (playlist_id,)).fetchone()
    if not row:
        raise _missing("片单")
    if row[0] != actor:
        raise ApiError(403, "FORBIDDEN", "只有创建者能修改片单")


def _items(cur, playlist_id, work_id=None):
    # Do not silently drop an existing item whose catalog data is incomplete.
    rows = cur.execute(LATEST + """
        SELECT i.playlist_id, i.work_id, i.recommendation, s.title, s.year
        FROM list_items i LEFT JOIN latest s USING (work_id)
        WHERE i.playlist_id = %s AND (%s::bigint IS NULL OR i.work_id = %s)
        ORDER BY i.work_id""", (playlist_id, work_id, work_id)).fetchall()
    for row in rows:
        if row["title"] is None:
            raise ApiError(500, "INTERNAL_ERROR", "作品资料不完整")
        row["work"] = dict(work_id=row["work_id"], title=row.pop("title"), year=row.pop("year"))
    return rows


@router.post("/playlists", status_code=201)
def create_playlist(request: Request, data: dict = Depends(playlist_body)):
    with transaction(request, write=True) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        row = cur.execute(
            """INSERT INTO playlists(owner_id, name, description) VALUES (%s, %s, %s)
               ON CONFLICT (owner_id, playlist_key(name)) DO NOTHING
               RETURNING playlist_id, owner_id, name, description, created_at""",
            (actor, data["name"], data["description"]),
        ).fetchone()
        if row is None:
            raise ApiError(409, "PLAYLIST_NAME_TAKEN", "已有同名片单", "name")
        return row


@router.patch("/playlists/{playlist_id}")
def edit_description(request: Request, playlist_id: str, data: dict = Depends(description_body)):
    key = identifier(playlist_id, "playlist_id")
    with transaction(request, write=True) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        _lock_playlist(db, key, actor)
        return cur.execute(
            """UPDATE playlists SET description = %s WHERE playlist_id = %s AND owner_id = %s
               RETURNING playlist_id, owner_id, name, description, created_at""",
            (data["description"], key, actor),
        ).fetchone()


@router.get("/users/{user_id}/playlists", dependencies=_empty)
def user_playlists(request: Request, user_id: str):
    user = identifier(user_id, "user_id")
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        if not cur.execute("SELECT 1 FROM users WHERE user_id = %s", (user,)).fetchone():
            raise _missing("用户")
        rows = cur.execute(
            """SELECT playlist_id, owner_id, name, description, created_at
               FROM playlists WHERE owner_id = %s ORDER BY created_at DESC, playlist_id""",
            (user,),
        ).fetchall()
        return {"items": rows}


@router.get("/playlists/{playlist_id}", dependencies=_empty)
def playlist(request: Request, playlist_id: str):
    key = identifier(playlist_id, "playlist_id")
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        row = cur.execute(
            """SELECT playlist_id, owner_id, name, description, created_at
               FROM playlists WHERE playlist_id = %s""", (key,),
        ).fetchone()
        if not row:
            raise _missing("片单")
        return {"playlist": row, "items": _items(cur, key)}


@router.post("/playlists/{playlist_id}/items", status_code=201)
def add_item(request: Request, playlist_id: str, data: dict = Depends(item_body)):
    key = identifier(playlist_id, "playlist_id")
    work = data["work_id"]
    with transaction(request, write=True) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        _lock_playlist(db, key, actor)
        if not cur.execute("SELECT 1 FROM works WHERE work_id = %s", (work,)).fetchone():
            raise _missing("作品")
        inserted = cur.execute(
            """INSERT INTO list_items(playlist_id, work_id, recommendation)
               SELECT playlist_id, %s, %s FROM playlists WHERE playlist_id = %s AND owner_id = %s
               ON CONFLICT ON CONSTRAINT list_items_pkey DO NOTHING""",
            (work, data["recommendation"], key, actor),
        ).rowcount
        if not inserted:
            raise ApiError(409, "ITEM_EXISTS", "已在片单中", "work_id")
        return _items(cur, key, work)[0]


@router.patch("/playlists/{playlist_id}/items/{work_id}")
def edit_recommendation(request: Request, playlist_id: str, work_id: str,
                        data: dict = Depends(recommendation_body)):
    key = identifier(playlist_id, "playlist_id")
    work = identifier(work_id, "work_id")
    with transaction(request, write=True) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        _lock_playlist(db, key, actor)
        if not cur.execute(
            "UPDATE list_items SET recommendation = %s WHERE playlist_id = %s AND work_id = %s",
            (data["recommendation"], key, work),
        ).rowcount:
            raise _missing("片单条目")
        return _items(cur, key, work)[0]


@router.delete("/playlists/{playlist_id}/items/{work_id}", status_code=204, dependencies=_empty)
def remove_item(request: Request, playlist_id: str, work_id: str):
    key = identifier(playlist_id, "playlist_id")
    work = identifier(work_id, "work_id")
    with transaction(request, write=True) as db:
        actor = require_user(request)["user_id"]
        _lock_playlist(db, key, actor)
        deleted = db.execute(
            """DELETE FROM list_items i USING playlists p
               WHERE i.playlist_id = p.playlist_id AND p.playlist_id = %s
                 AND p.owner_id = %s AND i.work_id = %s""", (key, actor, work),
        ).rowcount
        if not deleted:
            raise _missing("片单条目")
    return Response(status_code=204)


@router.delete("/playlists/{playlist_id}", status_code=204, dependencies=_empty)
def delete_playlist(request: Request, playlist_id: str):
    key = identifier(playlist_id, "playlist_id")
    with transaction(request, write=True) as db:
        actor = require_user(request)["user_id"]
        _lock_playlist(db, key, actor)
        db.execute("DELETE FROM playlists WHERE playlist_id = %s AND owner_id = %s", (key, actor))
    return Response(status_code=204)


@router.get("/reviews/{review_id}/likes", dependencies=_empty)
def count_likes(request: Request, review_id: str):
    key = identifier(review_id, "review_id")
    with transaction(request) as db:
        row = db.execute(
            """SELECT count(l.user_id) FROM reviews r LEFT JOIN review_likes l USING (review_id)
               WHERE r.review_id = %s GROUP BY r.review_id""", (key,),
        ).fetchone()
        if not row:
            raise _missing("站内短评")
        return dict(review_id=key, like_count=row[0])


def _set_like(request, key, liked):
    with transaction(request, write=True) as db:
        actor = require_user(request)["user_id"]
        # Serialize count-changing operations per review, including deletion.
        row = db.execute("SELECT user_id FROM reviews WHERE review_id = %s FOR NO KEY UPDATE",
                         (key,)).fetchone()
        if not row:
            raise _missing("站内短评")
        if liked:
            if row[0] == actor:
                raise ApiError(403, "FORBIDDEN", "不能给自己的短评点赞")
            inserted = db.execute(
                """INSERT INTO review_likes(user_id, review_id) VALUES (%s, %s)
                   ON CONFLICT ON CONSTRAINT review_likes_pkey DO NOTHING""", (actor, key),
            ).rowcount
            if not inserted:
                raise ApiError(409, "LIKE_EXISTS", "已为该短评点赞")
        else:
            db.execute("DELETE FROM review_likes WHERE user_id = %s AND review_id = %s", (actor, key))
        count, mine = db.execute(
            """SELECT count(*), count(*) FILTER (WHERE user_id = %s) > 0
               FROM review_likes WHERE review_id = %s""", (actor, key),
        ).fetchone()
        return dict(review_id=key, like_count=count, liked=mine)


@router.post("/reviews/{review_id}/likes", status_code=201, dependencies=_empty)
def like(request: Request, review_id: str):
    return _set_like(request, identifier(review_id, "review_id"), True)


@router.delete("/reviews/{review_id}/likes/me", dependencies=_empty)
def unlike(request: Request, review_id: str):
    return _set_like(request, identifier(review_id, "review_id"), False)
