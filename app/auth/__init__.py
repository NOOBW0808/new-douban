"""R2.1–R2.3. The application factory adds the /api prefix."""
from hashlib import sha256
from json import loads
from secrets import token_urlsafe
from unicodedata import normalize

from fastapi import APIRouter, Depends, Request, Response

from app.db import transaction
from app.errors import ApiError
from app.passwords import hash_password, verify_password
from .guards import account_from_row, require_same_origin, require_user, session_digest

__all__ = ["router", "require_user", "require_same_origin"]


def _invalid(field=None):
    return ApiError(422, "INVALID_INPUT", "请求参数不合法", field)


async def _check_request(request: Request, response: Response):
    require_same_origin(request)
    response.headers["Cache-Control"] = "no-store"
    if request.query_params or (request.method != "POST" and await request.body()):
        raise _invalid()


router = APIRouter(dependencies=[Depends(_check_request)])


def _unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise _invalid()
    return data


async def _credentials(request: Request, fields):
    # Decode once, preserving duplicate keys for validation before binding fields.
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise _invalid()
    try:
        data = loads((await request.body()).decode("utf-8"), object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError):
        raise _invalid() from None
    if not isinstance(data, dict) or data.keys() - set(fields):
        raise _invalid()
    for field in fields:
        value = data.get(field)
        if not isinstance(value, str):
            raise _invalid(field)
        if field != "password":
            value = value.strip()
            if "\x00" in value:
                raise _invalid(field)
        if not value or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise _invalid(field)
        data[field] = value
    data["username"] = normalize("NFC", data["username"])
    return data


async def _registration_body(request: Request):
    return await _credentials(request, ("username", "password", "nickname"))


async def _login_body(request: Request):
    return await _credentials(request, ("username", "password"))


@router.post("/users", status_code=201)
def register(request: Request, data: dict = Depends(_registration_body)):
    encoded = hash_password(data["password"])
    with transaction(request, write=True) as db:
        row = db.execute(
            """INSERT INTO users (username, password_hash, nickname) VALUES (%s, %s, %s)
               ON CONFLICT DO NOTHING
               RETURNING user_id, username, nickname, registered_at""",
            (data["username"], encoded, data["nickname"]),
        ).fetchone()
        if row is None:
            raise ApiError(409, "USERNAME_TAKEN", "用户名已被使用", "username")
        return account_from_row(row)


@router.post("/sessions", status_code=201)
def login(request: Request, response: Response, data: dict = Depends(_login_body)):
    with transaction(request, write=True) as db:
        row = db.execute(
            """SELECT user_id, username, nickname, registered_at, password_hash
               FROM users WHERE lower(username COLLATE "und-x-icu") = lower(%s::text COLLATE "und-x-icu")
               AND NOT is_demo""", (data["username"],),
        ).fetchone()
        if row is None:
            # Pay the same slow password derivation cost for an unknown account.
            hash_password(data["password"])
        if row is None or not verify_password(data["password"], row[4]):
            raise ApiError(401, "BAD_CREDENTIALS", "用户名或密码错误")
        sid = token_urlsafe(32)
        expires_at, = db.execute(
            """INSERT INTO auth_sessions (token_hash, user_id, expires_at)
               VALUES (%s, %s, clock_timestamp() + interval '24 hours') RETURNING expires_at""",
            (sha256(sid.encode("ascii")).digest(), row[0]),
        ).fetchone()
        result = {"account": account_from_row(row), "expires_at": expires_at}
    response.set_cookie("sid", sid, httponly=True, samesite="strict", path="/",
                        secure=request.url.scheme == "https")
    return result


@router.get("/me")
def me(request: Request):
    with transaction(request):
        return require_user(request)


@router.delete("/sessions/current", status_code=204)
def logout(request: Request):
    with transaction(request, write=True) as db:
        deleted = db.execute(
            """DELETE FROM auth_sessions
               WHERE token_hash = %s AND expires_at > clock_timestamp()""",
            (session_digest(request),),
        ).rowcount
        if not deleted:
            raise ApiError(401, "AUTH_REQUIRED", "请先登录")
    response = Response(status_code=204)
    response.delete_cookie("sid", httponly=True, samesite="strict", path="/",
                           secure=request.url.scheme == "https")
    return response
