"""Provision a dedicated, loopback-only PostgreSQL cluster. Never reset an existing DB."""
import argparse
import os
import secrets
import socket
import subprocess

import psycopg
from psycopg import sql

from app.settings import HOME, ROOT, PROFILES, connect

DATA = HOME / "pgdata"
OWNER = "nd_owner"
ENV = {k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}


def secret(user):
    path = HOME/user
    if not path.exists():
        with path.open("x", encoding="ascii") as f:
            f.write(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text(encoding="ascii")


def control(*args, check=True):
    return subprocess.run(["pg_ctl","-D",DATA,*args], env=ENV, check=check, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def start():
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not DATA.exists():
        secret(OWNER)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            (HOME/"port").write_text(str(sock.getsockname()[1]),encoding="ascii")
        subprocess.run(["initdb","-D",DATA,"-U",OWNER,"--pwfile",HOME/OWNER,"-E","UTF8",
                        "--locale=C","--auth=scram-sha-256"],env=ENV,check=True,stdout=subprocess.DEVNULL)
    if control("status",check=False):
        port = int((HOME/"port").read_text())
        opts = f"-h 127.0.0.1 -p {port} -c log_statement=none -c log_min_error_statement=panic"
        if os.name != "nt":
            opts += " -c unix_socket_directories=''"
        control("-w","-l",HOME/"server.log","-o",opts,"start")
    print("Local PostgreSQL",HOME,"port", (HOME/"port").read_text())


def provision(profile):
    if profile not in PROFILES:
        raise ValueError(profile)
    name = "douban_"+profile
    with psycopg.connect(host="127.0.0.1",hostaddr="127.0.0.1",port=int((HOME/"port").read_text()),
                          user=OWNER,password=secret(OWNER),dbname="postgres",autocommit=True) as db:
        db.execute("SELECT pg_advisory_lock(60600)")
        if not db.execute("SELECT 1 FROM pg_database WHERE datname=%s",(name,)).fetchone():
            db.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
        db.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(name)))
        for role in (["app","loader"] if profile in ("real","importcheck") else ["app"]):
            user = f"nd_{profile}_{role}"
            if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s",(user,)).fetchone():
                db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(user),
                                                                            sql.Literal(secret(user))))
            db.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(name),sql.Identifier(user)))
        with connect(profile,"owner") as owner:
            if not owner.execute("SELECT to_regclass('public.works')").fetchone()[0]:
                owner.execute((ROOT/"db/schema.sql").read_text(encoding="utf8"))
            if owner.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone() != (16,):
                raise RuntimeError("Expected 16 tables. For older databases see docs/upgrade-p17.md")
            with owner.transaction():
                owner.execute((ROOT/"db/upgrade_search.sql").read_text(encoding="utf8"))
                owner.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
                for line in (ROOT/"db/grants.sql").read_text(encoding="utf8").splitlines():
                    if not line.strip() or line.startswith("--"):
                        continue
                    if "{loader}" in line and profile not in ("real","importcheck"):
                        continue
                    owner.execute(sql.SQL(line).format(app=sql.Identifier(f"nd_{profile}_app"),
                                                       loader=sql.Identifier(f"nd_{profile}_loader")))
    print("Ready",name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command",choices=["setup","start","stop"])
    action = parser.parse_args().command
    if action == "stop":
        if DATA.exists() and control("status",check=False)==0:
            control("-m","fast","-w","stop")
        print("Local cluster stopped")
    else:
        start()
        if action=="setup":
            provision("real")
