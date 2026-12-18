import argparse
from app.settings import TESTS
from tests.fixtures import reset,check

if not __debug__:
    raise SystemExit("Assertions required")
parser = argparse.ArgumentParser()
parser.add_argument("action",choices=["reset","check"])
parser.add_argument("profile",choices=TESTS)
args = parser.parse_args()
if args.action=="reset":
    reset(args.profile)
check(args.profile)
