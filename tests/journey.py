"""Browser and recovery checks, only in the temporary cluster of tests.p16."""
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

import httpx
import psycopg
from playwright.sync_api import sync_playwright, expect
from psycopg import sql

from app.settings import HOME, ROOT, connect
from scripts import local_db as cluster
from scripts.seed_demo import seed_demo


@contextmanager
def server(url):
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                             "--port", url.split(":")[-1], "--log-level", "warning"],
                            env=dict(os.environ, NEWDOUBAN_PROFILE="real"))
    try:
        with httpx.Client(trust_env=False, timeout=2) as c:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("HTTP startup failed")
                try:
                    if c.get(url+"/health").status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(.1)
            else:
                raise TimeoutError("health")
        yield proc.pid
    finally:
        proc.terminate()
        proc.wait(10)


def snapshot(db):
    tables = {}
    for name, in db.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"):
        query = sql.SQL("SELECT to_jsonb(t)::text FROM public.{} t ORDER BY 1").format(sql.Identifier(name))
        rows = [row[0] for row in db.execute(query)]
        tables[name] = [len(rows), sha256("\n".join(rows).encode()).hexdigest()]
    seq = {}
    for name, in db.execute("SELECT sequencename FROM pg_sequences WHERE schemaname='public' ORDER BY 1"):
        seq[name] = db.execute(sql.SQL("SELECT last_value,is_called FROM public.{}").format(sql.Identifier(name))).fetchone()
    return tables, seq


def check_people(a, b, review, out):
    """B looks up and follows A, whose review is already visible to B."""
    def open_people(page):
        page.click('nav [href="#people"]')
        expect(page.locator("h1")).to_have_text("关注与粉丝")

    def lookup(uid):
        b.get_by_label("用户编号").fill(uid)
        b.get_by_role("button", name="查找用户").click()

    def check_profile(page, uid):
        expect(page.locator("h1")).to_have_text("用户主页")
        expect(page.locator("main p.row")).to_contain_text("用户编号 "+uid)
        expect(page.locator("main h2")).to_have_text("公开片单")
        assert page.url.endswith("#user/"+uid)

    def check_lists(followed):
        for page, section, name, uid, opposite in (
            (b, "following", "movie_a", aid, "followers"),
            (a, "followers", "movie_b", bid, "following"),
        ):
            open_people(page)
            expect(page.locator(f"#{section} article")).to_have_count(int(followed))
            expect(page.locator(f"#{opposite} article")).to_have_count(0)
            if followed:
                link=page.locator(f"#{section} a")
                expect(link).to_have_text(f"{name} · {uid}")
                link.click()
                check_profile(page, uid)
                expect(page.locator('[data-action=unfollow]')).to_have_count(int(page is b))
                expect(page.locator('[data-action=follow]')).to_have_count(int(page is a))

    def check_feed(visible):
        b.click('nav [href="#feed"]')
        expect(b.locator("h1")).to_have_text("关注动态")
        expect(b.locator("#events article")).to_have_count(2 if visible else 0)
        if visible:
            expect(b.locator("#events")).to_contain_text("5 星")
            expect(b.locator("#events")).to_contain_text("戏台与人生·终稿")
        else:
            expect(b.locator("#events")).to_have_text("暂无动态")

    aid=review.get_by_role("link").get_attribute("href").split("/")[-1]
    bid=str(b.request.get(b.url.split("#")[0]+"api/me").json()["user_id"])
    review.get_by_role("link").click()
    check_profile(b, aid)
    expect(b.locator("main section")).to_contain_text("暂无公开片单")
    open_people(b)
    expect(b.locator('main a[href="#lists"]')).to_have_count(0)
    for uid in ("0", "abc", "9223372036854775808"):
        lookup(uid)
        expect(b.locator("#notice")).to_have_text("请输入有效的用户编号")
        assert b.url.endswith("#people")
    lookup("999999")
    expect(b.locator("h1")).to_have_text("用户不存在")
    expect(b.locator('[data-action=follow]')).to_have_count(0)
    lookup(bid)
    check_profile(b, bid)
    expect(b.locator("main button")).to_have_count(0)
    b.click('main [href="#people"]')
    expect(b.locator("h1")).to_have_text("关注与粉丝")
    expect(b.locator("#following article")).to_have_count(0)
    expect(b.locator("#followers article")).to_have_count(0)
    b.get_by_label("用户编号").fill(aid)
    b.screenshot(path=out/"people.png", full_page=True)
    desktop=b.viewport_size
    b.set_viewport_size({"width":390,"height":844})
    assert b.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert b.locator("#following").bounding_box()["y"] < b.locator("#followers").bounding_box()["y"]
    b.get_by_label("用户编号").press("Enter")
    check_profile(b, aid)
    assert b.evaluate("document.documentElement.scrollWidth <= innerWidth")
    b.set_viewport_size(desktop)
    b.screenshot(path=out/"profile.png", full_page=True)
    print("PASS 390px 窄屏名单分行，查询和主页无横向溢出")
    print("PASS 短评作者与编号查询同一主页，非法编号留在原页，不存在可重查，本人无关注按钮")

    for attempt in range(3):
        b.click('[data-action=follow]')
        expect(b.locator("#notice")).to_have_text("已关注")
        expect(b.locator('[data-action=unfollow]')).to_be_visible()
        check_lists(True)
        check_feed(True)
        if attempt==2:
            break
        open_people(b)
        if attempt==0:
            b.click('#following a')
            check_profile(b, aid)
        b.click('[data-action=unfollow]')
        expect(b.locator("#notice")).to_have_text("已取消关注")
        check_lists(False)
        check_feed(False)
        open_people(b)
        lookup(aid)
        check_profile(b, aid)
    print("PASS B 关注 A、主页取关、再关注、列表取关、再关注，双向名单及链接正确，动态 2→0→2→0→2")
    return aid


def journey(scratch, out):
    if not (__debug__ and scratch.parent == Path(tempfile.gettempdir()).resolve()
            and scratch.name.startswith("newdouban-p17-") and HOME.resolve().is_relative_to(scratch)):
        raise RuntimeError("Only run inside tests.p16 --full")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with connect("real", "owner") as db:
        seed_demo(db)
    password = secrets.token_urlsafe(20)
    with sync_playwright() as pw, server(url) as pid:
        browser = pw.chromium.launch()
        a, b = browser.new_page(), browser.new_page()
        for page, name in [(a,"movie_a"),(b,"movie_b")]:
            page.on("dialog", lambda dialog: dialog.accept())
            page.goto(url+"/#signup")
            page.fill("[name=username]", name)
            page.fill("[name=nickname]", name)
            page.fill("[name=password]", password)
            page.click("main button.primary")
            expect(page.locator("h1")).to_have_text("登录")
            page.fill("[name=username]", name)
            page.fill("[name=password]", password)
            page.click("main button.primary")
            expect(page.locator("main h2")).to_have_text("共 40 部电影")
            page.fill("[name=q]", "霸王")
            page.get_by_label("剧情", exact=True).check()
            page.get_by_label("爱情", exact=True).check()
            page.click("main button.primary")
            expect(page.locator("main h2")).to_have_text("共 1 部电影")
            page.click(".card")
            expect(page.locator("#stats .score")).to_have_text("5.0")
            print("PASS", name, "注册、登录、40 部、霸王 + 剧情 + 爱情 → 1 部、5.0")
        def click(page, label):
            page.get_by_role("button", name=label, exact=True).click()

        for mark in ("想看","在看","看过"):
            click(a, mark)
            expect(a.locator('[aria-pressed=true]')).to_have_text(mark)
        for stars, label, score in [("2","提交评分","4.0"),("5","改分","5.0")]:
            a.select_option("[name=stars]",stars)
            click(a,label)
            expect(a.locator("#stats .score")).to_have_text(score)
            expect(a.locator("#stats")).to_contain_text("3 人评分")
            print("PASS",label,stars,score,"3 人")
        a.fill("[name=body]", "戏台与人生")
        click(a,"发表短评")
        a.get_by_text("编辑短评", exact=True).click()
        a.fill("[aria-label=修改正文]","戏台与人生·终稿")
        click(a,"保存修改")
        expect(a.locator("#reviews")).to_contain_text("戏台与人生·终稿")
        a.screenshot(path=out/"rating.png", full_page=True)
        b.reload()
        review = b.locator("#reviews article").filter(has_text="终稿")
        like = review.get_by_role("button", name="有用", exact=True)
        like.click()
        expect(review).to_contain_text("1 人觉得有用")
        like.click()
        expect(b.locator("#notice")).to_have_text("已为该短评点赞")
        expect(review).to_contain_text("1 人觉得有用")
        aid=check_people(a, b, review, out)
        b.screenshot(path=out/"feed.png", full_page=True)
        print("PASS 三态、发评、编辑、重复赞仍 1、关注后 2 条动态")
        a.click('nav [href="#lists"]')
        a.fill("[name=name]","周末重映")
        click(a,"创建片单")
        expect(a.locator("h1")).to_have_text("周末重映")
        a.goto(url+"/#work/1")
        a.get_by_text("加入片单", exact=True).click()
        a.fill("[name=recommendation]","值得重看")
        click(a,"确认加入")
        expect(a.locator("h1")).to_have_text("周末重映")
        expect(a.locator("article")).to_contain_text("值得重看")
        print("PASS 创建片单、添加电影并读回推荐语")
        guest=browser.new_page()
        guest.goto(url+"/#lists")
        guest.get_by_label("用户编号").fill(aid)
        click(guest,"查看公开片单")
        expect(guest.locator("h1")).to_have_text("用户主页")
        expect(guest.locator("main button")).to_have_count(0)
        guest.get_by_role("link", name="周末重映").click()
        expect(guest.locator("article")).to_contain_text("值得重看")
        expect(guest.locator("main button")).to_have_count(0)
        guest.close()
        print("PASS 游客从片单入口查询作者，公开推荐语可读，无关注或编辑入口")
        with connect("real","owner") as db:
            before, sequences = snapshot(db)
            assert len(before)==16 and all(v[0] for v in before.values())
            try:
                with db.transaction():
                    db.execute("INSERT INTO playlists(owner_id,name) VALUES(1,'rollback')")
                    db.execute("SELECT 1/0")
            except psycopg.errors.DivisionByZero:
                pass
            else:
                raise AssertionError("missing rollback")
            tables, sequences = snapshot(db)
            assert tables == before
            print("PASS 事务中途失败，16 表未改变")
        browser.close()

    cluster.control("-m","fast","-w","stop")
    cluster.start()
    with connect("real","owner") as db:
        assert snapshot(db) == (tables,sequences)
    print("PASS PostgreSQL 重启，16 表与序列一致")
    with httpx.Client(base_url=url,trust_env=False) as client:
        with server(url) as first:
            assert first != pid
            account = client.post("/api/sessions", json=dict(username="movie_a",password=password)).raise_for_status().json()["account"]
            records = client.get("/api/me/records").raise_for_status().json()
            assert all(records[k] for k in ("ratings","reviews","statuses","playlists"))
            with connect("real","owner") as db:
                expected = snapshot(db)
        with server(url) as second:
            assert first != second
            assert client.get("/api/me").raise_for_status().json() == account
            assert client.get("/api/me/records").raise_for_status().json() == records
            with connect("real","owner") as db:
                assert snapshot(db) == expected
            print("PASS 应用重启，会话、四类记录与全表一致")
    env = dict(cluster.ENV, PGPASSWORD=cluster.secret(cluster.OWNER))
    args = ["-w","-h","127.0.0.1","-p",(HOME/"port").read_text(),"-U",cluster.OWNER]
    dump = scratch/"backup.dump"
    for cmd in (["pg_dump",*args,"-Fc","-d","douban_real","-f",dump],
                ["createdb",*args,"-T","template0","journey_restore"],
                ["pg_restore",*args,"--exit-on-error","--no-owner","--no-acl","-d","journey_restore",dump]):
        subprocess.run(cmd,env=env,check=True,timeout=120)
    with psycopg.connect(host="127.0.0.1",port=args[4],user=cluster.OWNER,password=env["PGPASSWORD"],
                         dbname="journey_restore",options="-c timezone=UTC") as replica:
        restored = snapshot(replica)
        assert restored == expected
    with connect("real","owner") as db:
        assert snapshot(db) == expected
    (out/"restore.json").write_text(json.dumps(dict(before=expected,restored=restored),indent=2),encoding="utf8")
    print("PASS 备份恢复至新库，16 表行数、内容摘要与序列一致，原库不变")


if __name__ == "__main__":
    journey(*(Path(v).resolve() for v in sys.argv[1:]))
