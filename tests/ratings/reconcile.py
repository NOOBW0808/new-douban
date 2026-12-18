"""Independent T6 calculation. Use only committed rating detail for the oracle."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from app.settings import connect
from tests.fixtures import reset
from . import client, COMMENTS, VOTES

# Manual values: user and stars, count, sum, exact mean, histogram and display.
EMPTY = ([], 0, 0, None, [0, 0, 0, 0, 0], None)
FIVE = ([(1, 5)], 1, 5, 5, [0, 0, 0, 0, 1], "5.0")
BOTH = ([(1, 5), (2, 3)], 2, 8, 4, [0, 0, 1, 0, 1], "4.0")
CHANGED = ([(1, 1), (2, 3)], 2, 4, 2, [1, 0, 1, 0, 0], "2.0")
ONE = ([(1, 1)], 1, 1, 1, [1, 0, 0, 0, 0], "1.0")
FOUR = ([(1, 4)], 1, 4, 4, [0, 0, 0, 1, 0], "4.0")
FOURS = ([(1, 4), (2, 4)], 2, 8, 4, [0, 0, 0, 2, 0], "4.0")
FIVES = ([(1, 5), (2, 5)], 2, 10, 5, [0, 0, 0, 0, 2], "5.0")
THREE = ([(1, 5), (2, 5), (3, 1)], 3, 11, Fraction(11, 3), [1, 0, 0, 0, 2], "3.7")


def independent(db, work_id):
    rows = db.execute("SELECT user_id, stars FROM ratings WHERE work_id=%s ORDER BY user_id",
                      (work_id,)).fetchall()
    assert len({u for u, _ in rows}) == len(rows)
    votes = [star for _, star in rows]
    count, total = len(votes), sum(votes)
    mean = Fraction(total) / count if count else None
    bins = [votes.count(star) for star in range(1, 6)]
    assert sum(bins) == count
    assert sum(i * n for i, n in enumerate(bins, 1)) == total
    display = str((Decimal(total) / count).quantize(Decimal(".1"), ROUND_HALF_UP)) if count else None
    return rows, count, total, mean, bins, display


def summary(count, total, mean, bins, display):
    return f"{count} · {total} · {mean or '空'} · {','.join(map(str, bins))} · {display or '空'}"


def compare(stats, work_id, facts):
    _, count, total, mean, bins, display = facts
    # PG14 numeric division for the single recurring fraction in these examples.
    raw = Decimal("3.6666666666666667") if mean == Fraction(11, 3) else mean
    expected = dict(work_id=work_id, rating_count=count, star_sum=total, display_stars=display)
    expected.update({f"star_{star}": number for star, number in enumerate(bins, 1)})
    actual = stats["avg_stars"]
    assert actual is None if raw is None else isinstance(actual, str) and Decimal(actual) == raw
    assert stats == dict(expected, avg_stars=actual), (stats, expected)
    return summary(stats["rating_count"], stats["star_sum"], actual,
                   [stats[f"star_{i}"] for i in range(1, 6)], stats["display_stars"])


def get(browser, path):
    result = browser.get(path)
    assert result.status_code == 200, (path, result.status_code)
    return result.json()


def step(label, manual, response=None, status=200, reviews=3):
    written = None
    if response is not None:
        print(label, response.request.method, response.request.url.path, response.status_code, response.text)
        assert response.status_code == status
        payload = response.json()
        if status >= 400:
            assert payload["error"]["code"] == {403: "FORBIDDEN", 409: "RATING_EXISTS",
                                                422: "INVALID_INPUT"}[status]
        elif response.request.url.path.startswith(VOTES):
            written = payload["stats"]
    with connect("p09") as db:
        actual = {i: independent(db, i) for i in (1, 2)}
    print("committed", label, actual)
    assert actual == {1: manual, 2: BOTH}
    ranked = sorted((i for i in actual if actual[i][1]),
                    key=lambda i: (-actual[i][3], -actual[i][1], i))
    with client() as browser:
        board = get(browser, "/api/rankings")
        assert board["total"] == len(ranked)
        assert [item["work"]["work_id"] for item in board["items"]] == ranked
        for work_id, facts in actual.items():
            route = f"/api/works/{work_id}"
            detail = get(browser, route)
            public = get(browser, route + "/stats")
            if work_id == 1:
                assert (len(detail["tags"]), len(detail["reviews"])) == (2, reviews)
                assert detail["sources"][0]["reference_rating"]["value"] == 7.5
                assert len(detail["sources"][0]["comments"]) == 5
            detail_text = compare(detail["stats"], work_id, facts)
            public_text = compare(public, work_id, facts)
            write_text = compare(written, work_id, facts) if work_id == 1 and written else "—"
            rank_text = "不上榜"
            if work_id in ranked:
                item = board["items"][ranked.index(work_id)]
                assert item["work"] == {key: detail[key] for key in ("work_id", "title", "year")}
                rank = 1 + sum((actual[i][3], actual[i][1]) > (facts[3], facts[1]) for i in ranked)
                assert item["rank_no"] == rank
                rank_text = f"第{rank}名 " + compare(item["stats"], work_id, facts)
            hand = manual if work_id == 1 else BOTH
            print("|", label, status, "|", "X" if work_id == 1 else "Y", "|", facts[0],
                  "|", summary(*hand[1:]), "|", summary(*facts[1:]), "|", write_text,
                  "|", detail_text, "|", public_text, "|", rank_text, "| 无 |")
    if written and "rating" in payload:
        return f"{VOTES}/{payload['rating']['publication_seq']}"


@contextmanager
def sample():
    reset("p09")
    with client("jia") as a, client("yi") as b, client("bing") as c:
        yield a, b, c


def mixed_writes():
    with sample() as (a, b, c), ThreadPoolExecutor(3) as pool:
        def vote(user, stars):
            response = user.post(VOTES, json={"stars": stars})
            assert response.status_code == 201
            return f"{VOTES}/{response.json()['rating']['publication_seq']}"

        first, second = vote(a, 5), vote(b, 2)
        gate = Barrier(3, timeout=10)

        def submit(action):
            gate.wait()
            return action().status_code

        futures = [pool.submit(submit, action) for action in (
            lambda: a.patch(first, json={"stars": 1}),
            lambda: b.delete(second),
            lambda: c.post(VOTES, json={"stars": 5}),
        )]
        assert [f.result() for f in futures] == [200, 200, 201]
        step("并发改删增", ([(1, 1), (3, 5)], 2, 6, 3, [1, 0, 0, 0, 1], "3.0"))


def run():
    mixed_writes()
    with sample() as (a, b, _):
        step("0 初查", EMPTY)
        first = step("1 甲5", FIVE, a.post(VOTES, json={"stars": 5}), 201)
        second = step("2 乙3", BOTH, b.post(VOTES, json={"stars": 3}), 201)
        step("3 甲改1", CHANGED, a.patch(first, json={"stars": 1}))
        step("4 乙删", ONE, b.delete(second))
        step("5 甲删", EMPTY, a.delete(first))

    with sample() as (a, b, _):
        step("A1 甲4", FOUR, a.post(VOTES, json={"stars": 4}), 201)
        step("A2 乙4", FOURS, b.post(VOTES, json={"stars": 4}), 201)
        step("A3 加评", FOURS, a.post(COMMENTS, json={"body": "第四条"}), 201, reviews=4)

    with sample() as (a, b, _):
        first = step("B1 甲5", FIVE, a.post(VOTES, json={"stars": 5}), 201)
        step("B2 重复1", FIVE, a.post(VOTES, json={"stars": 1}), 409)
        step("B3 乙改甲", FIVE, b.patch(first, json={"stars": 1}), 403)
        step("B4 甲传3.5", FIVE, a.patch(first, json={"stars": 3.5}), 422)

    with sample() as (a, b, c):
        step("C1 甲5", FIVE, a.post(VOTES, json={"stars": 5}), 201)
        step("C2 乙5", FIVES, b.post(VOTES, json={"stars": 5}), 201)
        step("C3 丙1", THREE, c.post(VOTES, json={"stars": 1}), 201)

    with sample() as (a, _, _c):
        first = step("D1 甲5", FIVE, a.post(VOTES, json={"stars": 5}), 201)
        step("D2 删末票", EMPTY, a.delete(first))


if __name__ == "__main__":
    try:
        run()
    finally:
        reset("p09")
    print("PASS P09 T6 all steps")
