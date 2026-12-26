"""Project-local cluster. Credentials live outside the checkout."""
import hashlib
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
KEY = hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]
HOME = Path(os.getenv("LOCALAPPDATA", Path.home())) / "NewDouban" / KEY
TESTS = ("p07","p08","p09","p10","p11","m2","m3","p12","p13a","p13b","p13c","m4","p15")
PROFILES = ("real","importcheck",*TESTS)


def connect(profile, role="app"):
    if profile not in PROFILES or role not in ("app","loader","owner"):
        raise ValueError("Unknown database profile or role")
    user = "nd_owner" if role == "owner" else f"nd_{profile}_{role}"
    return psycopg.connect(host="127.0.0.1", hostaddr="127.0.0.1",
        port=int((HOME/"port").read_text()), dbname="douban_"+profile, user=user,
        password=(HOME/user).read_text(encoding="ascii"),
        connect_timeout=int(os.getenv("NEWDOUBAN_CONNECT_TIMEOUT", "5")),
        options="-c timezone=UTC -c search_path=pg_catalog,public", autocommit=True)
