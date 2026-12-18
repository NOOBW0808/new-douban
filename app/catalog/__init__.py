"""Public catalog endpoints, mounted under /api by create_app."""
from unicodedata import normalize

from fastapi import APIRouter, Depends, Request
from psycopg.rows import dict_row

from app.db import transaction
from app.errors import ApiError
from . import queries


async def _no_body(request: Request):
    if await request.body():
        raise ApiError(422, "INVALID_INPUT", "浏览请求不接受正文")


router = APIRouter(dependencies=[Depends(_no_body)])


def _query(request, allowed=()):
    params = request.query_params
    for field in params:
        if field not in allowed:
            raise ApiError(422, "INVALID_INPUT", "不支持此参数", field)
        if field != "tag_id" and len(params.getlist(field)) > 1:
            raise ApiError(422, "INVALID_INPUT", "此参数不可重复", field)
    return params


def _number(value, field, minimum=1, maximum=2**63 - 1):
    digits = value.lstrip("0") or "0"
    if value.isascii() and value.isdecimal() and len(digits) <= 19:
        number = int(digits)
        if minimum <= number <= maximum:
            return number
    raise ApiError(422, "INVALID_INPUT", "请输入范围内的十进制整数", field)


@router.get("/works")
def works(request: Request):
    params = _query(request, ("q", "tag_id", "limit", "offset"))
    q = normalize("NFC", params.get("q", "").strip())
    if "\x00" in q:
        raise ApiError(422, "INVALID_INPUT", "关键词含无效字符", "q")
    tags = sorted({_number(value, "tag_id") for value in params.getlist("tag_id")})
    limit = _number(params.get("limit", "20"), "limit", maximum=100)
    offset = _number(params.get("offset", "0"), "offset", minimum=0)
    with transaction(request) as db:
        statement = queries.SEARCH if q else queries.PAGE
        total, items = db.execute(statement, dict(q=q, tags=tags, limit=limit, offset=offset)).fetchone()
        return dict(items=items, limit=limit, offset=offset, total=total)


@router.get("/tags")
def tags(request: Request):
    _query(request)
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        return {"items": cur.execute(queries.TAGS).fetchall()}


@router.get("/works/{work_id}")
def detail(request: Request, work_id: str):
    _query(request)
    key = (_number(work_id, "work_id"),)
    with transaction(request) as db, db.cursor(row_factory=dict_row) as cur:
        work = cur.execute(queries.DETAIL, key).fetchone()
        if work is None:
            raise ApiError(404, "NOT_FOUND", "作品不存在", "work_id")
        if work["version_no"] is None:
            raise ApiError(500, "INTERNAL_ERROR", "作品资料不完整")
        work["sources"] = cur.execute(queries.SOURCES, key).fetchall()
        work["stats"] = cur.execute(queries.STATS, key).fetchone()
        work["reviews"] = cur.execute(queries.REVIEWS, key).fetchall()
        return work
