"""Data tests on the production tables: the SQL checks, as pass/fail assertions."""

from pathlib import Path

import pytest

from acr.athena import render, run_query

pytestmark = pytest.mark.integration
CHECKS = Path(__file__).resolve().parents[2] / "sql" / "checks"


def rows(check: str) -> list[list[str]]:
    """Run a check file and return its data rows (Athena's first row is the header)."""
    return run_query(render((CHECKS / check).read_text(encoding="utf-8"))).rows[1:]


def test_curated_tables_keep_every_raw_row():
    assert all(r[3] == "true" for r in rows("curated_row_counts.sql"))


def test_every_numeric_observation_parses():
    assert rows("numeric_parse.sql")[0][1] == "0"


def test_no_feature_uses_data_after_prediction_time():
    patients, *leaks = rows("leakage.sql")[0]
    assert int(patients) > 0
    assert all(int(v) == 0 for v in leaks)


def test_funnel_only_ever_shrinks():
    counts = [int(v) for v in rows("cohort_funnel.sql")[0]]
    assert counts == sorted(counts, reverse=True)
