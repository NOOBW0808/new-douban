"""Run P05A in an ephemeral loopback PostgreSQL cluster, no third-party Python modules."""
from hashlib import sha256
from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
SCHEMA = HERE.parents[1] / "db" / "schema.sql"


def run_cluster(temp, extra_files, extension=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    # Do not inherit a service, remote address, database name or credentials.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PG")}
    env.update(PGHOST="127.0.0.1", PGPORT=str(port), PGUSER="p05a",
               PGCLIENTENCODING="UTF8", PGTZ="UTC", PGCONNECT_TIMEOUT="5")
    data = temp / "cluster"
    log = temp / "server.log"
    password_file = temp / "pw"
    password_file.write_text(secrets.token_hex(32), encoding="ascii")

    def run(*args, sql=None):
        # The Windows postmaster can inherit pg_ctl's pipe, delaying EOF until shutdown.
        if args[0] == "pg_ctl":
            subprocess.run(args, env=env, cwd=temp, check=True, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        result = subprocess.run(args, env=env, cwd=temp, input=sql, encoding="utf-8",
                                errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if args[0] == "psql" or result.returncode:
            print(result.stdout, end="", flush=True)
        result.check_returncode()

    def check_db(name, files):
        def psql(sql):
            run("psql", "-X", "-qAt", "-w", "-v", "ON_ERROR_STOP=1", "-d", name,
                "-f", "-", sql=sql)
        run("createdb", "-w", "-T", "template0", name)
        psql("SELECT current_database(),current_setting('server_version'),count(*) "
             "FROM pg_tables WHERE schemaname = 'public';")
        for path in [SCHEMA, *files]:
            raw = path.read_bytes()
            print(path.name, sha256(raw).hexdigest(), flush=True)
            psql(raw.decode("utf-8-sig"))

    run("initdb", "-D", data, "-U", "p05a", "-E", "UTF8", "--locale=C",
        "--auth=scram-sha-256", "--pwfile", password_file)
    env["PGPASSWORD"] = password_file.read_text(encoding="ascii")
    password_file.unlink()
    opts = f"-h 127.0.0.1 -p {port} -c log_min_messages=warning"
    if os.name != "nt":
        opts += " -c unix_socket_directories=''"
    try:
        run("pg_ctl", "-D", data, "-l", log, "-o", opts, "-w", "start")
        check_db("p05a_test", [HERE / "checks.sql"])
        if extra_files:
            check_db("m1_check", extra_files)
        if extension:
            check_db("p05e_test", [])
            extension(env, "p05e_test")
    except Exception:
        if log.exists():
            print(log.read_text(encoding="utf-8", errors="replace")[-1500:])
        raise
    finally:
        if (data / "postmaster.pid").exists():
            run("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="p05a-") as directory:
        run_cluster(Path(directory), [Path(x).resolve() for x in sys.argv[1:]])
    print("PASS temporary cluster stopped and removed")
