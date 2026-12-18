"""One synchronous transaction around identity checks, queries and response construction."""
from contextlib import contextmanager

from psycopg.pq import TransactionStatus

from app.errors import ApiError
from app.settings import connect


@contextmanager
def transaction(request, *, write=False):
    if hasattr(request.state, "db"):
        raise RuntimeError("Reuse request.state.db in the active transaction")
    with connect(request.app.state.profile) as db, db.transaction():
        if not write:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        request.state.db = db
        try:
            yield db
        finally:
            del request.state.db


def lock_accounts(db, *user_ids):
    if db.info.transaction_status != TransactionStatus.INTRANS:
        raise RuntimeError("An active write transaction is required")
    wanted = sorted(set(user_ids))
    if not wanted:
        raise ValueError("At least one account is required")
    rows = db.execute("SELECT user_id FROM users WHERE user_id=ANY(%s::bigint[]) "
                      "ORDER BY user_id FOR NO KEY UPDATE", (wanted,)).fetchall()
    if [row[0] for row in rows] != wanted:
        raise ApiError(404,"NOT_FOUND","用户不存在")
    return wanted
