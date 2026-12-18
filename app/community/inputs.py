"""Validate the exact input shapes before entering synchronous DB handlers."""
from json import loads

from fastapi import Request

from app.errors import ApiError

MAX_ID = 2**63 - 1


def invalid(field=None):
    return ApiError(422, "INVALID_INPUT", "请求参数不合法", field)


def identifier(value: str, field: str) -> int:
    digits = value.lstrip("0")
    if (value.isascii() and value.isdecimal() and 1 <= len(digits) <= 19
            and int(digits) <= MAX_ID):
        return int(digits)
    raise invalid(field)


async def no_query(request: Request):
    if request.query_params:
        raise invalid()


async def no_body(request: Request):
    if await request.body():
        raise invalid()


def _unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise invalid()
    return data


async def _body(request, fields, optional=()):
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise invalid()
    try:
        data = loads((await request.body()).decode("utf-8"), object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(data, dict) or data.keys() - set(fields):
        raise invalid()
    for field in fields:
        value = data.get(field, "" if field in optional else None)
        if field == "work_id":
            if type(value) is not int or not 1 <= value <= MAX_ID:
                raise invalid(field)
        else:
            if not isinstance(value, str) or (field == "name" and not value.strip()) or "\x00" in value:
                raise invalid(field)
            if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
                raise invalid(field)
            data[field] = value.strip()
    return data


async def playlist_body(request: Request):
    return await _body(request, ("name", "description"), ("description",))


async def item_body(request: Request):
    return await _body(request, ("work_id", "recommendation"), ("recommendation",))


async def description_body(request: Request):
    return await _body(request, ("description",))


async def recommendation_body(request: Request):
    return await _body(request, ("recommendation",))
