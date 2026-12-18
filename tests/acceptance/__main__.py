"""One full run. Output goes to a sibling NewDouban-materials/test-runs directory."""
import argparse
import sys
import traceback

from tests.fixtures import check
from .audit import PROFILE, service, log
from .business import accounts, browse, content, playlists, likes, social
from .constraints import constraints, concurrent
from .setup import imports, restore
from .stats import stats


def main():
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", default="run")
    parser.add_argument("--package", action="store_true", help="T1-01M checks source metadata only")
    args = parser.parse_args()
    from . import audit
    root = audit.BASE.resolve()
    audit.BASE = root / args.directory
    if audit.BASE.resolve().parent != root:
        raise ValueError("Invalid result directory")
    print("T1-01M metadata only" if args.package else "T1-01 full HTML")
    log.start("acceptance")
    interrupted = []
    try:
        with service():
            for f in [imports,accounts,browse,content,constraints,stats,playlists,likes,social,concurrent]:
                try:
                    if f is imports:
                        imports(package=args.package)
                    else:
                        f()
                except Exception as exc:
                    interrupted.append(f.__name__)
                    # Only file/line and exception type to avoid exposing login data.
                    print("INTERRUPTED",f.__name__,type(exc).__name__,
                          [(frame.name,frame.lineno) for frame in traceback.extract_tb(exc.__traceback__)])
                    if log.steps:
                        log.verify(f.__name__+" 中断","完成",type(exc).__name__)
    finally:
        restore()
        check(PROFILE)
        passed = log.finish()
    print("INTERRUPTED",interrupted)
    if interrupted or not passed:
        sys.exit(1)
    print("PASS P13A")


if __name__ == "__main__":
    main()
