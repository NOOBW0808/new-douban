"""Keep JSON types intact, including the distinction between 4 and 4.0."""
from json import loads

from fastapi import Request

from app.errors import ApiError


def invalid(field=None):
    return ApiError(422, "INVALID_INPUT", "请求参数不合法", field)


def number(raw, field, minimum=1, maximum=2**63 - 1):
    digits = raw.lstrip("0") or "0"
    if raw.isascii() and raw.isdecimal() and len(digits) <= 19:
        value = int(digits)
        if minimum <= value <= maximum:
            return value
    raise invalid(field)


def single_field(pairs):
    if len(pairs) != 1:
        raise invalid()
    return dict(pairs)


async def value(request: Request, field):
    media = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if media != "application/json":
        raise invalid()
    try:
        data = loads((await request.body()).decode("utf-8"), object_pairs_hook=single_field)
    except (ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(data, dict) or set(data) != {field}:
        raise invalid(field)
    return data[field]


async def stars_input(request: Request):
    stars = await value(request, "stars")
    if type(stars) is not int or not 1 <= stars <= 5:
        raise ApiError(422, "INVALID_INPUT", "星级须为 1 至 5 的整数", "stars")
    return stars


async def status_input(request: Request):
    status = await value(request, "status")
    if status not in ("想看", "在看", "看过"):
        raise invalid("status")
    return status


async def review_input(request: Request):
    body = await value(request, "body")
    if not isinstance(body, str) or not body.strip() or "\x00" in body:
        raise invalid("body")
    try:
        body.encode("utf-8")
    except UnicodeEncodeError:
        raise invalid("body") from None
    return body.strip()


async def check_request(request: Request):
    if request.query_params or (request.method in ("GET", "DELETE") and await request.body()):
        raise invalid()
