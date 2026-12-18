"""Start a short-lived loopback HTTP server using the P06 factory and real profile."""
import json
import socket
from threading import Thread
import time
from urllib.request import build_opener, ProxyHandler

import uvicorn

from app.main import create_app
from app.settings import connect
from scripts.import_data import BASELINE, counts, frozen_movies, reconcile


def main():
    with connect("real") as db, db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        assert counts(db)==BASELINE
        for m in frozen_movies():
            wid, sid, version = db.execute("""SELECT work_id,snapshot_id,version_no
                FROM works JOIN source_snapshots USING(work_id)
                WHERE site=%s AND subject_id=%s AND sha256=%s""",
                tuple(m["source"][k] for k in ("site","subject_id","sha256"))).fetchone()
            assert version==1
            reconcile(db,wid,sid,version,m)
        print("PASS persisted 40 complete movies",db.info.dbname,db.info.server_version,counts(db))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(create_app(profile="real"),log_level="warning"))
        worker = Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        worker.start()
        try:
            deadline = time.monotonic()+10
            while not server.started:
                assert worker.is_alive() and time.monotonic()<deadline
                time.sleep(.02)
            with build_opener(ProxyHandler({})).open(f"http://127.0.0.1:{port}/health",timeout=5) as response:
                data = json.load(response)
                assert response.status==200 and data=={"status":"ok","database":"postgresql"}
                print("PASS Uvicorn",port,"GET /health",response.status,data)
        finally:
            server.should_exit=True
            worker.join(10)
        assert not worker.is_alive()
        print("PASS HTTP server stopped")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
