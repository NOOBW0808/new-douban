"""Run with python -B -X utf8 -m tests.p16 <new-run-name>. Never uses an existing cluster."""
import argparse
import json
import time
from contextlib import contextmanager
from contextlib import redirect_stdout
import os
from pathlib import Path
import subprocess
import sys
import tempfile


@contextmanager
def stage(out, name):
    start = time.time_ns() // 1_000_000
    state = {"result": "FAIL"}
    try:
        yield state
    except BaseException:
        raise
    else:
        state["result"] = "PASS" if state.get("exit", 0) == 0 else "FAIL"
    finally:
        with (out/"modules.jsonl").open("a", encoding="utf8") as stream:
            print(json.dumps(dict(module=name, start=start, stop=time.time_ns()//1_000_000, **state)), file=stream)


def run(out, scratch, full=False):
    for name in list(os.environ):
        if name.upper().startswith("PG"):
            del os.environ[name]
    if full and os.name == "nt" and "LOCALAPPDATA" in os.environ:
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path(os.environ["LOCALAPPDATA"])/"ms-playwright"))
    os.environ.update(LOCALAPPDATA=str(scratch), NEWDOUBAN_PROFILE="m3", NEWDOUBAN_CONNECT_TIMEOUT="15")
    from scripts import local_db as cluster
    from tests.fixtures import reset
    from tests.p16.checks import checks
    if not cluster.HOME.is_relative_to(scratch) or cluster.HOME.exists():
        raise RuntimeError("Refusing non-temporary cluster")
    failures = []
    try:
        cluster.start()
        with stage(out, "upgrade"), (out/"upgrade.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            checks()
        print("PASS migration, SQL, HTTP")
        cluster.provision("real")
        from scripts.import_data import main as load_movies
        with stage(out, "import"), (out/"import.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            load_movies()
            load_movies()
        # Only this runner's disposable real profile may receive synthetic batches.
        from tests.p16.checks import check_batches
        with stage(out, "batches"), (out/"batches.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            check_batches(scratch)
        print("PASS batch import, replay and restart")
        for profile, module in [
            (None,"source_check"), (None,"import_check"), (None,"common_check"),
            (None,"startup_check"), (None,"test_seed_demo"), ("p08","auth"), ("p07","catalog"), ("p10","community"), ("p11","social"),
            ("p09","ratings.write"), ("p09","ratings.ranking"), ("p09","ratings.reconcile"),
            (None,"m2_check"), (None,"m3_check"), ("p13a","acceptance"), (None,"sql.run")
        ] + ([(None, "report_check"), (None, "manual_page_check"), (None, "db_experiments"), (None, "catalog_plans"), (None, "journey")] if full else []):
            if profile:
                reset(profile)
            cmd = [sys.executable,"-B","-X","utf8","-m","tests."+module]
            if module == "acceptance":
                cmd.extend([out.name, "--package"])
            if module == "journey":
                cmd.extend([str(scratch), str(out)])
            if module == "db_experiments":
                cmd.append(str(out))
            with stage(out, module) as state, (out/(module+".log")).open("xb") as log:
                ret = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
                state["exit"] = ret.returncode
            print(module,ret.returncode,flush=True)
            if ret.returncode:
                failures.append(module)
    finally:
        if (cluster.DATA/"postmaster.pid").exists():
            cluster.control("-m","fast","-w","stop")
    if failures:
        raise SystemExit(f"Failed: {failures}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    name = args.name
    base = Path(__file__).resolve().parents[2].parent / "NewDouban-materials" / "test-runs"
    if not name.isidentifier():
        raise SystemExit("Use a new simple directory name")
    target = base/name
    if target.exists() and any(p.name != "provenance.json" for p in target.iterdir()):
        raise SystemExit("Choose a new run directory")
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="newdouban-p17-") as folder:
        run(target, Path(folder), args.full)
    print("PASS P17, temporary cluster removed")
