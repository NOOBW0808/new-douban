"""Status, rating and review mutations. Commit before returning to FastAPI."""
from contextlib import contextmanager

from fastapi import APIRouter, Depends, Request, Response
from psycopg.rows import dict_row

from app.auth import require_user
from app.catalog.queries import LATEST_CARD, STATS
from app.db import lock_accounts, transaction
from app.errors import ApiError
from .inputs import check_request, invalid, number, review_input, stars_input, status_input

router = APIRouter()
_mutations = APIRouter(dependencies=[Depends(check_request)])


@contextmanager
def _author(request):
    with transaction(request, write=True) as db, db.cursor(row_factory=dict_row) as cur:
        account = require_user(request)
        lock_accounts(db, account["user_id"])
        yield cur, account


def _work(cur, work_id):
    key = number(work_id, "work_id")
    if not cur.execute("SELECT 1 FROM works WHERE work_id=%s", (key,)).fetchone():
        raise ApiError(404, "NOT_FOUND", "作品不存在", "work_id")
    return key


def _stats(cur, key):
    row = cur.execute(STATS, (key,)).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "作品不存在", "work_id")
    return row


def _owned(row, actor, kind):
    if row is None:
        raise ApiError(404, "NOT_FOUND", kind + "不存在")
    if row["user_id"] != actor:
        raise ApiError(403, "FORBIDDEN", "只能操作自己的" + kind)
    return row


@_mutations.put("/works/{work_id}/status")
def set_status(request: Request, work_id: str, status=Depends(status_input)):
    with _author(request) as (cur, account):
        key = (account["user_id"], _work(cur, work_id))
        saved = cur.execute(
            """INSERT INTO work_statuses(user_id, work_id, status) VALUES (%s, %s, %s)
               ON CONFLICT (user_id, work_id) DO UPDATE SET status=excluded.status
               WHERE work_statuses.status IS DISTINCT FROM excluded.status RETURNING *""",
            (*key, status),
        ).fetchone()
        if saved is None:  # Same value. Do not fire the timestamp refresh trigger.
            saved = cur.execute("SELECT * FROM work_statuses WHERE user_id=%s AND work_id=%s",
                                key).fetchone()
        return saved


@_mutations.post("/works/{work_id}/ratings", status_code=201)
def rate(request: Request, work_id: str, stars=Depends(stars_input)):
    with _author(request) as (cur, account):
        key = _work(cur, work_id)
        row = cur.execute(
            """INSERT INTO ratings(user_id, work_id, stars) VALUES (%s, %s, %s)
               ON CONFLICT ON CONSTRAINT ratings_pkey DO NOTHING RETURNING *""",
            (account["user_id"], key, stars),
        ).fetchone()
        if row is None:
            raise ApiError(409, "RATING_EXISTS", "已评，请点击“改分”修改原评分", "work_id")
        row["stars"] = int(row["stars"])
        return dict(rating=row, stats=_stats(cur, key))


def _rating(cur, actor, work_id, publication_seq):
    key = (number(work_id, "work_id"), number(publication_seq, "publication_seq"))
    row = cur.execute("SELECT * FROM ratings WHERE work_id=%s AND publication_seq=%s",
                      key).fetchone()
    return _owned(row, actor, "评分"), (actor, *key)


@_mutations.patch("/works/{work_id}/ratings/{publication_seq}")
def edit_rating(request: Request, work_id: str, publication_seq: str, stars=Depends(stars_input)):
    with _author(request) as (cur, account):
        row, key = _rating(cur, account["user_id"], work_id, publication_seq)
        old = row["stars"]
        if old != stars:
            row = cur.execute(
                """UPDATE ratings SET stars=%s
                   WHERE user_id=%s AND work_id=%s AND publication_seq=%s RETURNING *""",
                (stars, *key),
            ).fetchone()
        row["stars"] = int(row["stars"])
        return dict(old_stars=int(old), rating=row, stats=_stats(cur, row["work_id"]))


@_mutations.delete("/works/{work_id}/ratings/{publication_seq}")
def delete_rating(request: Request, work_id: str, publication_seq: str):
    with _author(request) as (cur, account):
        row, key = _rating(cur, account["user_id"], work_id, publication_seq)
        cur.execute("DELETE FROM ratings WHERE user_id=%s AND work_id=%s AND publication_seq=%s",
                    key)
        return dict(work_id=row["work_id"], publication_seq=row["publication_seq"],
                    stats=_stats(cur, row["work_id"]))


def _review(cur, actor, review_id):
    key = number(review_id, "review_id")
    row = cur.execute("SELECT * FROM reviews WHERE review_id=%s", (key,)).fetchone()
    return _owned(row, actor, "短评")


def _review_result(cur, account, row):
    likes = cur.execute("SELECT count(*) AS n FROM review_likes WHERE review_id=%s",
                        (row["review_id"],)).fetchone()
    return dict(row, is_demo=False, nickname=account["nickname"], like_count=likes["n"])


@_mutations.post("/works/{work_id}/reviews", status_code=201)
def publish(request: Request, work_id: str, body=Depends(review_input)):
    with _author(request) as (cur, account):
        row = cur.execute(
            "INSERT INTO reviews(user_id, work_id, body) VALUES (%s, %s, %s) RETURNING *",
            (account["user_id"], _work(cur, work_id), body),
        ).fetchone()
        return _review_result(cur, account, row)


@_mutations.patch("/reviews/{review_id}")
def edit_review(request: Request, review_id: str, body=Depends(review_input)):
    with _author(request) as (cur, account):
        row = _review(cur, account["user_id"], review_id)
        if row["body"] != body:
            row = cur.execute(
                "UPDATE reviews SET body=%s WHERE user_id=%s AND review_id=%s RETURNING *",
                (body, account["user_id"], row["review_id"]),
            ).fetchone()
        return _review_result(cur, account, row)


@_mutations.delete("/reviews/{review_id}", status_code=204)
def delete_review(request: Request, review_id: str):
    with _author(request) as (cur, account):
        row = _review(cur, account["user_id"], review_id)
        cur.execute("DELETE FROM reviews WHERE user_id=%s AND review_id=%s",
                    (account["user_id"], row["review_id"]))
        return Response(status_code=204)


router.include_router(_mutations)


@router.get("/works/{work_id}/stats", dependencies=[Depends(check_request)])
def stats(request: Request, work_id: str):
    key = number(work_id, "work_id")
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        return _stats(cur, key)


async def _pagination(request: Request):
    if await request.body():
        raise invalid()
    params = request.query_params
    for field in params:
        if field not in ("limit", "offset") or len(params.getlist(field)) != 1:
            raise invalid(field)
    return (number(params.get("limit", "20"), "limit", maximum=100),
            number(params.get("offset", "0"), "offset", minimum=0))


# Distinct fractions with positive bigint denominators differ by at least
# 1 / (2**63 - 1)**2 > 1e-38. Integer division at scale 40 preserves order
# and exact ties. Do not include work_id in the rank window.
_RANKINGS = f"""
WITH ranked AS (
    SELECT s.*, rank() OVER (
        ORDER BY div(s.star_sum::numeric * 1e40::numeric, s.rating_count) DESC,
                 s.rating_count DESC
    ) AS rank_no
    FROM work_rating_stats s WHERE s.rating_count > 0
), page AS (
    SELECT * FROM ranked ORDER BY rank_no, work_id LIMIT %s OFFSET %s
)
SELECT page.work_id, page.rating_count, page.star_sum, page.avg_stars::text, page.display_stars::text,
       page.star_1, page.star_2, page.star_3, page.star_4, page.star_5, l.title, l.year, page.rank_no
FROM page LEFT JOIN LATERAL ({LATEST_CARD}) l ON true
ORDER BY page.rank_no, page.work_id
"""


@router.get("/rankings")
def rankings(request: Request, page=Depends(_pagination)):
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        total, = db.execute("SELECT count(*) FROM work_rating_stats WHERE rating_count > 0").fetchone()
        items = []
        for row in cur.execute(_RANKINGS, page):
            if row["title"] is None:
                raise ApiError(500, "INTERNAL_ERROR", "作品资料不完整")
            card = dict(work_id=row["work_id"], title=row.pop("title"), year=row.pop("year"))
            items.append(dict(work=card, rank_no=row.pop("rank_no"), stats=row))
        return dict(items=items, limit=page[0], offset=page[1], total=total)
