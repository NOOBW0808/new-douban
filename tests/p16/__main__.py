"""Run with python -B -X utf8 -m tests.p16 <new-run-name>. Never uses an existing cluster."""
import argparse
from contextlib import redirect_stdout
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(out, scratch):
    for name in list(os.environ):
        if name.upper().startswith("PG"):
            del os.environ[name]
    os.environ.update(LOCALAPPDATA=str(scratch), NEWDOUBAN_PROFILE="m3")
    from scripts import local_db as cluster
    from tests.fixtures import reset
    from tests.p16.checks import checks
    if not cluster.HOME.is_relative_to(scratch) or cluster.HOME.exists():
        raise RuntimeError("Refusing non-temporary cluster")
    failures = []
    try:
        cluster.start()
        with (out/"upgrade.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            checks()
        print("PASS migration, SQL, HTTP")
        cluster.provision("real")
        from scripts.import_data import main as load_movies
        with (out/"import.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            load_movies()
            load_movies()
        # Only this runner's disposable real profile may receive synthetic batches.
        from tests.p16.checks import check_batches
        with (out/"batches.log").open("x", encoding="utf8") as log, redirect_stdout(log):
            check_batches(scratch)
        print("PASS batch import, replay and restart")
        for profile, module in [
            (None,"source_check"), (None,"import_check"), (None,"common_check"),
            (None,"startup_check"), (None,"test_seed_demo"), ("p08","auth"), ("p07","catalog"), ("p10","community"), ("p11","social"),
            ("p09","ratings.write"), ("p09","ratings.ranking"), ("p09","ratings.reconcile"),
            (None,"m2_check"), (None,"m3_check"), ("p13a","acceptance"), (None,"sql.run")
        ]:
            if profile:
                reset(profile)
            cmd = [sys.executable,"-B","-X","utf8","-m","tests."+module]
            if module == "acceptance":
                cmd.extend([out.name, "--package"])
            with (out/(module+".log")).open("xb") as log:
                ret = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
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
    name = parser.parse_args().name
    base = Path(__file__).resolve().parents[2].parent / "NewDouban-materials" / "test-runs"
    if not name.isidentifier():
        raise SystemExit("Use a new simple directory name")
    target = base/name
    target.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="newdouban-p17-") as folder:
        run(target, Path(folder))
    print("PASS P17, temporary cluster removed")
