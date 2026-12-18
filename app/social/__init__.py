"""Private social routes. The application factory adds /api."""
from datetime import datetime
import re

from fastapi import APIRouter, Depends, Request, Response
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from app.auth import require_user
from app.db import lock_accounts, transaction
from app.errors import ApiError
from . import queries


async def _no_body(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if await request.body():
        raise ApiError(422, "INVALID_INPUT", "此操作不接受正文")


router = APIRouter(prefix="/me", dependencies=[Depends(_no_body)])


def _params(request, allowed=()):
    params = request.query_params
    for name in params:
        if name not in allowed or len(params.getlist(name)) != 1:
            raise ApiError(422, "INVALID_INPUT", "不支持或重复的参数", name)
    return params


def _positive(value, field, maximum=2**63 - 1):
    digits = value.lstrip("0")
    if digits and len(digits) <= 19 and digits.isascii() and digits.isdecimal():
        number = int(digits)
        if number <= maximum:
            return number
    raise ApiError(422, "INVALID_INPUT", "请输入范围内的正整数", field)


def _participants(request, db, user_id):
    actor = require_user(request)["user_id"]
    _params(request)
    target = _positive(user_id, "user_id")
    if actor == target:
        raise ApiError(422, "SELF_FOLLOW", "不能关注或取关自己", "user_id")
    lock_accounts(db, target)
    return actor, target


@router.post("/following/{user_id}", status_code=201)
def follow(request: Request, user_id: str):
    with transaction(request, write=True) as db:
        actor, target = _participants(request, db, user_id)
        try:
            db.execute("INSERT INTO follow_periods(follower_id, followed_id) VALUES (%s, %s)",
                       (actor, target))
        except UniqueViolation as exc:
            if exc.diag.constraint_name != "one_open_follow":
                raise
            raise ApiError(409, "FOLLOW_EXISTS", "已关注该用户", "user_id") from None
        return {"followed_id": target, "following": True}


@router.delete("/following/{user_id}")
def unfollow(request: Request, user_id: str):
    with transaction(request, write=True) as db:
        actor, target = _participants(request, db, user_id)
        db.execute("""UPDATE follow_periods SET end_seq = DEFAULT
                      WHERE follower_id = %s AND followed_id = %s AND end_seq IS NULL""",
                   (actor, target))
        return {"followed_id": target, "following": False}


def _people(request, query):
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        _params(request)
        return {"items": cur.execute(query, (actor,)).fetchall()}


@router.get("/following")
def following(request: Request):
    return _people(request, queries.FOLLOWING)


@router.get("/followers")
def followers(request: Request):
    return _people(request, queries.FOLLOWERS)


@router.get("/records")
def records(request: Request):
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        _params(request)
        return {name: cur.execute(query, (actor,)).fetchall()
                for name, query in queries.RECORDS.items()}


def _before(params):
    at, seq = params.get("before_at"), params.get("before_seq")
    if at is None and seq is None:
        return None, None
    if at is None or seq is None:
        raise ApiError(422, "INVALID_INPUT", "请同时提供游标时间和发表号")
    try:
        # Preserve the full UTC timestamp, including microseconds, across pages.
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|\+00:00)", at):
            raise ValueError
        instant = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        raise ApiError(422, "INVALID_INPUT", "游标时间须为 UTC 时间", "before_at") from None
    return instant, _positive(seq, "before_seq")


@router.get("/feed")
def feed(request: Request):
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        actor = require_user(request)["user_id"]
        params = _params(request, ("limit", "before_at", "before_seq"))
        limit = _positive(params.get("limit", "20"), "limit", 100)
        at, seq = _before(params)
        items = cur.execute(queries.FEED, dict(reader=actor, at=at, seq=seq, size=limit+1)).fetchall()
        before = None
        if len(items) > limit:
            items = items[1:]
            before = dict(before_at=items[0]["created_at"], before_seq=items[0]["publication_seq"])
        return {"items": [{k: v for k, v in row.items() if v is not None} for row in items],
                "next_before": before}
