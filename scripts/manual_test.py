"""Persistent isolated manual acceptance site."""
import os
import socket
from pathlib import Path
import uvicorn

def main():
    with socket.socket() as check:
        check.bind(("127.0.0.1",8011))
    os.environ["LOCALAPPDATA"] = str(Path(__file__).resolve().parents[1]/".local"/"manual")
    for key in list(os.environ):
        if key.upper().startswith("PG"):
            del os.environ[key]
    from scripts import local_db
    from scripts.import_data import main as load
    from scripts.seed_demo import seed_demo
    from app.settings import ROOT, connect
    from app.main import create_app
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse
    local_db.start()
    try:
        local_db.provision("real")
        load()
        with connect("real","owner") as db:
            seed_demo(db)
        app = create_app(profile="real")
        @app.get("/testing/allure.html")
        def dashboard():
            return FileResponse(ROOT/"docs/testing/allure.html")
        @app.get("/testing/readiness")
        def readiness():
            from datetime import datetime
            with connect("real","app") as db:
                # Read-only transaction. Never reset or modify manual records.
                db.execute("SET TRANSACTION READ ONLY")
                total=db.execute("SELECT count(*) FROM works").fetchone()[0]
                work=db.execute("SELECT work_id FROM works WHERE site='douban_movie' AND subject_id='1291546'").fetchone()
                if not work:
                    return dict(ready=False,messages=["目标电影缺失，无法使用默认预期"])
                wid=work[0]
                votes=db.execute("SELECT u.username,r.stars FROM ratings r JOIN users u USING(user_id) WHERE work_id=%s ORDER BY u.username",(wid,)).fetchall()
                reviews=db.execute("SELECT count(*) FROM reviews r JOIN users u USING(user_id) WHERE work_id=%s AND NOT u.is_demo",(wid,)).fetchone()[0]
                stats=db.execute("SELECT rating_count,star_sum,display_stars,star_1,star_2,star_3,star_4,star_5 FROM work_rating_stats WHERE work_id=%s",(wid,)).fetchone()
                extra=db.execute("SELECT count(*) FROM users WHERE NOT is_demo").fetchone()[0]
            ready=total==40 and votes==[("demo_frame",5),("demo_reel",5)] and reviews==0
            return dict(ready=ready,checked=datetime.now().astimezone().isoformat(timespec="seconds"),
                        movies=total,work_id=wid,ratings=stats[0],star_sum=stats[1],display=stats[2],bins=list(stats[3:]),
                        manual_reviews=reviews,manual_accounts=extra,
                        messages=["电影评分和短评满足首次基线，请继续确认 A、B 为全新账号。" if ready else
                                  "当前已有变更或数据不符。继续本轮时按已完成步骤核对；首次测试请记录差异，不自动清库。"])
        app.mount("/testing",StaticFiles(directory=ROOT/"docs/testing/manual",html=True),name="testing")
        print("人工记录 http://127.0.0.1:8011/testing/\n独立测试网站 http://127.0.0.1:8011/",flush=True)
        uvicorn.run(app,host="127.0.0.1",port=8011)
    finally:
        local_db.control("-m","fast","-w","stop")

if __name__ == "__main__":
    main()
