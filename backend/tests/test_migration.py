"""SQLite -> PostgreSQL migration script, run as a subprocess against a scratch PG database.

Runs only when TEST_DATABASE_URL points at PostgreSQL (needs a server and CREATEDB rights).
"""

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

PG_URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not PG_URL.startswith("postgresql"), reason="needs PostgreSQL")
BACKEND = Path(__file__).resolve().parents[1]


def run(args, env_extra):
    env = {**os.environ, **env_extra, "SECRET_KEY": "x" * 40, "APP_ENV": "test", "ANTHROPIC_API_KEY": ""}
    return subprocess.run([sys.executable, *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=300)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_sqlite_to_postgres_migration():
    tmp = tempfile.mkdtemp(prefix="mig-")
    sqlite_file = f"{tmp}/legacy.db"

    # 1. build a legacy SQLite database with real scored data
    r = run(["-m", "scripts.bootstrap", "--demo-data", "12"], {"DATABASE_URL": f"sqlite:///{sqlite_file}"})
    assert r.returncode == 0, r.stdout + r.stderr
    before_hash = sha(sqlite_file)

    # 2. scratch PostgreSQL database with the Alembic schema
    admin = create_engine(PG_URL, isolation_level="AUTOCOMMIT")
    name = "returntrust_migration_scratch"
    with admin.connect() as c:
        c.execute(text(f"DROP DATABASE IF EXISTS {name}"))
        c.execute(text(f"CREATE DATABASE {name}"))
    target = make_url(PG_URL).set(database=name).render_as_string(hide_password=False)
    try:
        r = run(["-m", "alembic", "upgrade", "head"], {"DATABASE_URL": target})
        assert r.returncode == 0, r.stdout + r.stderr
        eng = create_engine(target)

        def count(t):
            with eng.connect() as c:
                return c.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()

        # 3. dry run writes nothing
        r = run(["-m", "scripts.migrate_sqlite_to_postgres", "--sqlite-path", sqlite_file, "--target-url", target, "--dry-run"], {})
        assert r.returncode == 0, r.stdout + r.stderr
        assert count("return_requests") == 0

        # 4. real run copies everything and verifies counts
        r = run(["-m", "scripts.migrate_sqlite_to_postgres", "--sqlite-path", sqlite_file, "--target-url", target], {})
        assert r.returncode == 0, r.stdout + r.stderr
        src = create_engine(f"sqlite:///{sqlite_file}")
        for t in ["return_requests", "risk_assessments", "risk_drivers", "review_cases", "audit_logs"]:
            with src.connect() as c:
                n_src = c.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()
            assert n_src > 0 and count(t) == n_src, t

        # 5. sequences advanced: inserting a new row must not collide with copied PKs
        with eng.begin() as c:
            c.execute(text("INSERT INTO audit_logs (timestamp, actor, event_type) VALUES (now(), 'seq-check', 'TEST')"))
        assert count("audit_logs") > 0

        # 6. a second run is refused (never mixes into non-empty tables)
        r = run(["-m", "scripts.migrate_sqlite_to_postgres", "--sqlite-path", sqlite_file, "--target-url", target], {})
        assert r.returncode != 0

        # 7. the SQLite source file was never modified
        assert sha(sqlite_file) == before_hash
        eng.dispose()
    finally:
        with admin.connect() as c:
            c.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
