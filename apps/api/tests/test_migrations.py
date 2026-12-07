"""Roundtrip Alembic migration test from 0001 through 0007 on isolated SQLite."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect

API_DIR = Path(__file__).resolve().parents[1]


def test_alembic_0001_to_0007_roundtrip_on_sqlite(tmp_path: Path) -> None:
    db_file = tmp_path / "migration_roundtrip.sqlite"
    env = dict(os.environ)
    env["GAMEOPS_DATABASE_URL"] = f"sqlite:///{db_file}"

    alembic_bin = str(Path(sys.executable).parent / "alembic")

    for cmd in (
        [alembic_bin, "upgrade", "head"],
        [alembic_bin, "downgrade", "base"],
        [alembic_bin, "upgrade", "head"],
    ):
        res = subprocess.run(
            cmd,
            cwd=str(API_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{cmd} failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"

    engine = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    expected = {
        "review_reports",
        "triage_feedback",
        "ai_call_ledger",
        "ai_briefings",
        "ai_feature_caches",
        "proposal_decisions",
        "ops_runs",
        "ops_run_steps",
        "ops_drafts",
        "ops_audit_log",
        "mock_ops_applied",
    }
    assert expected.issubset(tables)
