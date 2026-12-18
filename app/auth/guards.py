"""Request checks shared by authentication and restricted business routes."""
from hashlib import sha256
from urllib.parse import urlsplit

from fastapi import Request

from app.errors import ApiError


def _origin(url: str, *, referer=False):
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or parts.netloc.endswith(":")
            or (not referer and (parts.path or "?" in url or "#" in url))):
        raise ValueError("Invalid origin")
    port = parts.port if parts.port is not None else (443 if parts.scheme == "https" else 80)
    return parts.scheme, parts.hostname, port


def require_same_origin(request: Request) -> None:
    """Reject conflicting browser provenance on writes. Allow headerless local clients."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    headers = request.headers
    try:
        expected = _origin(str(request.base_url), referer=True)
        for name in ("origin", "referer", "sec-fetch-site"):
            if len(headers.getlist(name)) > 1:
                raise ValueError
        if "sec-fetch-site" in headers and headers["sec-fetch-site"] != "same-origin":
            raise ValueError
        if "origin" in headers and _origin(headers["origin"]) != expected:
            raise ValueError
        if "referer" in headers and _origin(headers["referer"], referer=True) != expected:
            raise ValueError
        if "sec-fetch-mode" in headers and not any(
                name in headers for name in ("origin", "referer", "sec-fetch-site")):
            raise ValueError
    except ValueError:
        raise ApiError(403, "FORBIDDEN", "仅允许同源写入") from None


def session_digest(request: Request) -> bytes:
    sid = request.cookies.get("sid")
    if not sid:
        raise ApiError(401, "AUTH_REQUIRED", "请先登录")
    return sha256(sid.encode("utf-8")).digest()


def account_from_row(row) -> dict:
    """Only the public-to-owner columns, even when login selects a verifier too."""
    return dict(user_id=row[0], username=row[1], nickname=row[2], registered_at=row[3])


def require_user(request: Request) -> dict:
    """Call inside transaction(request, ...). Never take an actor ID from input."""
    require_same_origin(request)
    row = request.state.db.execute(
        """SELECT user_id, username, nickname, registered_at
           FROM auth_sessions JOIN users USING (user_id)
           WHERE NOT is_demo AND token_hash = %s AND expires_at > clock_timestamp()""",
        (session_digest(request),),
    ).fetchone()
    if row is None:
        raise ApiError(401, "AUTH_REQUIRED", "请先登录")
    return account_from_row(row)
