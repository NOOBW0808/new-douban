"""Acceptance run for P06. Resets only dedicated profiles, serially."""
from types import SimpleNamespace
from app.db import transaction,lock_accounts
from app.errors import ApiError
from app.settings import connect, TESTS
from tests.fixtures import check,reset
from scripts.import_data import counts,BASELINE


def main():
    for invalid in ("real","importcheck","unlisted"):
        try:
            reset(invalid)
        except ValueError:
            print("PASS refused",invalid)
        else:
            raise AssertionError(invalid)

    for profile in TESTS:
        reset(profile)
        check(profile)

    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(profile="p07")),state=SimpleNamespace())
    try:
        with transaction(request,write=True) as db:
            assert lock_accounts(db,3,1,2,1)==[1,2,3]
            db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5)")
            lock_accounts(db,999)
    except ApiError as e:
        assert e.status==404
        print("PASS ordered locks 1,2,3 and missing target triggers rollback")
    else:
        raise AssertionError("missing user")
    assert not hasattr(request.state,"db")
    check("p07")
    with transaction(request,write=True) as db:
        lock_accounts(db,1,2)
        db.execute("INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5)")
        db.execute("UPDATE ratings SET stars=4 WHERE user_id=1 AND work_id=1")
        db.execute("INSERT INTO review_likes(user_id,review_id) VALUES (1,1)")
        db.execute("INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2)")
        assert db.execute("UPDATE follow_periods SET end_seq=DEFAULT WHERE follower_id=1 AND followed_id=2 "
                          "AND end_seq IS NULL RETURNING end_seq>start_seq").fetchone()==(True,)
    with connect("p07") as db:
        assert db.execute("SELECT stars FROM rating_history").fetchall()==[(5,)]
        assert db.execute("SELECT stars FROM ratings WHERE work_id=1").fetchall()==[(4,)]
        assert db.execute("SELECT count(*) FROM review_likes").fetchone()==(1,)
        assert db.execute("SELECT has_database_privilege('douban_p08','CONNECT'),"
                          "has_database_privilege('douban_real','CONNECT')").fetchone()==(False,False)
        print("PASS p07 edits persisted, old version visible, dedicated close, no CONNECT to p08/real")
    check("p08")
    reset("p07")
    check("p07")
    with connect("real") as db:
        assert counts(db)==BASELINE
        assert db.execute("SELECT count(*) FROM users").fetchone()==(0,)
        print("PASS reset and isolation, real",counts(db),"users=0")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
