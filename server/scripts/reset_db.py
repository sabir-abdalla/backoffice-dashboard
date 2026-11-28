"""Drop every table and rebuild the demo dataset.

Run from the ``server`` directory so ``app`` is importable:

    python scripts/reset_db.py --yes          # drop, recreate, seed
    python scripts/reset_db.py --yes --no-seed  # drop and recreate empty

The target database is taken from ``server/.env`` (or the ``DATABASE_URL``
environment variable). All data in it will be deleted.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import models  # noqa: F401  (registers the tables on Base.metadata)
from app.database import BASE_URL_MASKED, Base, SessionLocal, engine
from app.services.seed import seed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yes", action="store_true", help="required confirmation")
    parser.add_argument("--no-seed", action="store_true", help="leave the tables empty")
    args = parser.parse_args()

    if not args.yes:
        print("Refusing to drop every table without --yes.")
        print(f"Target: {BASE_URL_MASKED}")
        return 1

    print(f"Resetting {BASE_URL_MASKED} ...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("Schema recreated.")

    if not args.no_seed:
        db = SessionLocal()
        try:
            seed(db)
            print("Demo data seeded.")
        finally:
            db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
