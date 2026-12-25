"""
migrate_sqlite_to_postgres.py -- copy existing SQLite records into PostgreSQL.

    cd backend
    python -m scripts.migrate_sqlite_to_postgres --dry-run     # look first
    python -m scripts.migrate_sqlite_to_postgres               # then copy

Safety properties (this script never deletes or modifies anything):
  * The SQLite file is opened READ-ONLY and is left untouched, so it doubles
    as your backup.
  * The PostgreSQL schema must already exist (`alembic upgrade head`).
  * It refuses to write into any table that already contains rows (except
    the two reference tables, which are simply skipped if non-empty), so it
    can never mix with or overwrite existing PostgreSQL data.
  * Everything is copied in ONE transaction: either all tables are copied or
    none are.
  * Primary keys are preserved (so relationships stay intact) and the
    auto-increment sequences are advanced afterwards.
  * Row counts are verified table-by-table before the transaction commits.
"""

import argparse
import sqlite3
import sys
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select, text

from app.config import DATABASE_URL, DB_PATH
from app.models.db_models import Base

REFERENCE_TABLES = {"model_versions", "policy_configs"}
# `users` did not exist in the SQLite era; it is created empty by Alembic.


def sqlite_engine_readonly(path: Path):
    uri = f"file:{path.as_posix()}?mode=ro"
    return create_engine("sqlite://", creator=lambda: sqlite3.connect(uri, uri=True))


def plan(src, dst):
    src_tables = set(inspect(src).get_table_names())
    dst_tables = set(inspect(dst).get_table_names())
    missing = [t.name for t in Base.metadata.sorted_tables if t.name not in dst_tables]
    if missing:
        sys.exit(f"The PostgreSQL schema is incomplete (missing: {', '.join(missing)}).\n"
                 "Run `alembic upgrade head` first.")

    steps = []
    with src.connect() as s, dst.connect() as d:
        for table in Base.metadata.sorted_tables:          # parents before children
            if table.name not in src_tables:
                steps.append((table, 0, 0, "not in SQLite (new table) - skipped"))
                continue
            n_src = s.execute(select(func.count()).select_from(table)).scalar_one()
            n_dst = d.execute(select(func.count()).select_from(table)).scalar_one()
            if n_src == 0:
                steps.append((table, 0, n_dst, "empty in SQLite - nothing to copy"))
            elif n_dst and table.name in REFERENCE_TABLES:
                steps.append((table, n_src, n_dst, "reference table already seeded - skipped"))
            elif n_dst:
                steps.append((table, n_src, n_dst, "BLOCKED: target table already has rows"))
            else:
                steps.append((table, n_src, n_dst, "will copy"))
    return steps


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sqlite-path", default=str(DB_PATH), help=f"source SQLite file (default: {DB_PATH})")
    ap.add_argument("--target-url", default=DATABASE_URL, help="target PostgreSQL URL (default: DATABASE_URL)")
    ap.add_argument("--dry-run", action="store_true", help="show the plan and exit without writing")
    ap.add_argument("--batch-size", type=int, default=1000)
    args = ap.parse_args()

    path = Path(args.sqlite_path)
    if not path.exists():
        sys.exit(f"SQLite file not found: {path}")
    if args.target_url.startswith("sqlite"):
        sys.exit("The target must be PostgreSQL. Set DATABASE_URL (or pass --target-url).")

    src = sqlite_engine_readonly(path)
    dst = create_engine(args.target_url)

    steps = plan(src, dst)
    print(f"Source : {path}  (read-only)")
    print(f"Target : {dst.url.render_as_string(hide_password=True)}\n")
    print(f"{'table':<20}{'sqlite rows':>12}{'pg rows':>10}  action")
    for table, n_src, n_dst, action in steps:
        print(f"{table.name:<20}{n_src:>12}{n_dst:>10}  {action}")

    blocked = [t.name for t, _, _, a in steps if a.startswith("BLOCKED")]
    if blocked:
        sys.exit(f"\nAborting: {', '.join(blocked)} already contain data in PostgreSQL. "
                 "Nothing was written. Migrate into an empty database.")
    if args.dry_run:
        print("\nDry run only - nothing was written.")
        return

    to_copy = [(t, n) for t, n, _, a in steps if a == "will copy"]
    if not to_copy:
        print("\nNothing to copy.")
        return

    with src.connect() as s, dst.begin() as d:           # one transaction on the target
        for table, expected in to_copy:
            result = s.execute(select(table))
            copied = 0
            while True:
                rows = result.fetchmany(args.batch_size)
                if not rows:
                    break
                d.execute(table.insert(), [dict(r._mapping) for r in rows])
                copied += len(rows)
            actual = d.execute(select(func.count()).select_from(table)).scalar_one()
            if copied != expected or actual != expected:
                raise RuntimeError(f"Row-count mismatch for {table.name}: sqlite={expected} "
                                   f"copied={copied} postgres={actual}. Rolling back.")
            # advance the serial sequence past the copied ids
            if "id" in table.c and table.c.id.primary_key:
                d.execute(text(
                    "SELECT setval(pg_get_serial_sequence(:t, 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table.name}), 1), "
                    f"(SELECT COUNT(*) FROM {table.name}) > 0)"
                ), {"t": table.name})
            print(f"  copied {copied:>6} rows -> {table.name}")
        # leaving the `with` block commits; any exception above rolls everything back
    print("\nMigration committed. Counts verified for every table. The SQLite file was not modified.")


if __name__ == "__main__":
    main()
