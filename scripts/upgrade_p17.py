"""Back up the local P16 database and migrate it in one maintenance window."""
from datetime import datetime
import os
import subprocess

from app.settings import HOME, ROOT, connect


def main():
    with connect("real", "owner") as db:
        if db.execute("SELECT current_database(), to_regclass('public.follow_periods') IS NOT NULL, "
                      "to_regclass('public.follows') IS NULL, EXISTS (SELECT FROM information_schema.columns "
                      "WHERE table_schema='public' AND table_name='users' AND column_name='is_demo')").fetchone() != ("douban_real", True, True, True):
            raise RuntimeError("Expected the project P16 database. See docs/upgrade-p17.md")
        backup = HOME / datetime.now().strftime("douban_real_p16_%Y%m%d_%H%M%S_%f.dump")
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PG")}
        env["PGPASSWORD"] = (HOME / "nd_owner").read_text(encoding="ascii")
        subprocess.run(["pg_dump", "-w", "-Fc", "-h", "127.0.0.1", "-p", str(db.info.port),
                        "-U", db.info.user, "-d", db.info.dbname, "-f", backup], env=env, check=True)
        subprocess.run(["pg_restore", "--list", backup], check=True, stdout=subprocess.DEVNULL)
        print("Backup:", backup, flush=True)
        db.execute((ROOT / "db/upgrade_p17.sql").read_text(encoding="utf8"))
        print("P17 migration committed")


if __name__ == "__main__":
    main()
