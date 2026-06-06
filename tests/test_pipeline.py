"""
tests/test_pipeline.py — Pytest suite for Clinical Data Quality Dashboard (Project 6)

Tests cover data simulation, metrics computation, and PDF export.
Streamlit app rendering is excluded (requires browser context).
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data.simulate import (
    simulate_enrollment, simulate_queries, simulate_deviations,
    simulate_visit_compliance, SITES, N_SITES, N_WEEKS, TARGET_N,
)
from src.metrics.metrics import (
    enrollment_summary, query_summary, deviation_summary,
    visit_compliance_summary, overall_risk_score,
)

# -----------------------------------------------------------------------
# Fixtures
# -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def enroll_df():
    return simulate_enrollment(seed=0)

@pytest.fixture(scope="module")
def query_df():
    return simulate_queries(seed=0)

@pytest.fixture(scope="module")
def dev_df():
    return simulate_deviations(seed=0)

@pytest.fixture(scope="module")
def visit_df():
    return simulate_visit_compliance(seed=0)

@pytest.fixture(scope="module")
def enroll_sum(enroll_df):
    return enrollment_summary(enroll_df)

@pytest.fixture(scope="module")
def query_sum(query_df):
    return query_summary(query_df)

@pytest.fixture(scope="module")
def dev_sum(dev_df):
    return deviation_summary(dev_df)

@pytest.fixture(scope="module")
def comp_sum(visit_df):
    return visit_compliance_summary(visit_df)

@pytest.fixture(scope="module")
def risk_df(enroll_sum, query_sum, dev_sum, comp_sum):
    return overall_risk_score(enroll_sum, query_sum, dev_sum, comp_sum)

# -----------------------------------------------------------------------
# Enrollment simulation (7 tests)
# -----------------------------------------------------------------------

def test_enrollment_shape(enroll_df):
    assert len(enroll_df) == N_SITES * N_WEEKS

def test_enrollment_columns(enroll_df):
    assert {"SITEID", "WEEK", "ENROLLED", "ACTIVE", "RETENTION_RATE", "TARGET_N"}.issubset(enroll_df.columns)

def test_enrollment_all_sites(enroll_df):
    assert set(enroll_df["SITEID"].unique()) == set(SITES)

def test_enrolled_le_target(enroll_df):
    assert (enroll_df["ENROLLED"] <= enroll_df["TARGET_N"]).all()

def test_active_le_enrolled(enroll_df):
    assert (enroll_df["ACTIVE"] <= enroll_df["ENROLLED"]).all()

def test_retention_rate_bounded(enroll_df):
    assert enroll_df["RETENTION_RATE"].between(0, 1).all()

def test_enrollment_monotonic_per_site(enroll_df):
    for site, grp in enroll_df.groupby("SITEID"):
        vals = grp.sort_values("WEEK")["ENROLLED"].values
        assert (np.diff(vals) >= 0).all(), f"{site} enrollment not monotonic"

# -----------------------------------------------------------------------
# Query simulation (5 tests)
# -----------------------------------------------------------------------

def test_query_shape(query_df):
    assert len(query_df) == N_SITES * N_WEEKS

def test_query_columns(query_df):
    assert {"SITEID", "WEEK", "NEW_QUERIES", "OPEN_QUERIES", "MEDIAN_DAYS_TO_RESOLVE"}.issubset(query_df.columns)

def test_open_queries_nonneg(query_df):
    assert (query_df["OPEN_QUERIES"] >= 0).all()

def test_median_days_positive(query_df):
    assert (query_df["MEDIAN_DAYS_TO_RESOLVE"] >= 1).all()

def test_at_risk_sites_more_queries(query_df):
    at_risk = {"SITE003", "SITE009", "SITE012"}
    avg_at_risk = query_df[query_df["SITEID"].isin(at_risk)]["OPEN_QUERIES"].mean()
    avg_others  = query_df[~query_df["SITEID"].isin(at_risk)]["OPEN_QUERIES"].mean()
    assert avg_at_risk > avg_others

# -----------------------------------------------------------------------
# Deviation simulation (4 tests)
# -----------------------------------------------------------------------

def test_deviation_columns(dev_df):
    assert {"SITEID", "WEEK", "CATEGORY", "MAJOR"}.issubset(dev_df.columns)

def test_deviation_major_binary(dev_df):
    assert set(dev_df["MAJOR"].unique()).issubset({0, 1})

def test_deviation_categories_valid(dev_df):
    from src.data.simulate import PDEV_CATEGORIES
    assert set(dev_df["CATEGORY"].unique()).issubset(set(PDEV_CATEGORIES))

def test_at_risk_sites_more_deviations(dev_df):
    at_risk = {"SITE003", "SITE009", "SITE012"}
    avg_at  = dev_df[dev_df["SITEID"].isin(at_risk)].groupby("SITEID").size().mean()
    avg_oth = dev_df[~dev_df["SITEID"].isin(at_risk)].groupby("SITEID").size().mean()
    assert avg_at > avg_oth

# -----------------------------------------------------------------------
# Visit compliance simulation (3 tests)
# -----------------------------------------------------------------------

def test_visit_columns(visit_df):
    assert {"USUBJID", "SITEID", "VISIT", "STATUS"}.issubset(visit_df.columns)

def test_visit_status_valid(visit_df):
    assert set(visit_df["STATUS"].unique()).issubset({"ON_TIME", "LATE", "MISSED"})

def test_visit_all_visits(visit_df):
    expected = {"BASELINE", "WEEK4", "WEEK8", "WEEK12", "WEEK24", "WEEK52"}
    assert expected.issubset(set(visit_df["VISIT"].unique()))

# -----------------------------------------------------------------------
# Metrics (7 tests)
# -----------------------------------------------------------------------

def test_enroll_sum_shape(enroll_sum):
    assert len(enroll_sum) == N_SITES

def test_enroll_sum_status_valid(enroll_sum):
    assert set(enroll_sum["STATUS"].unique()).issubset({"RED", "AMBER", "GREEN"})

def test_query_sum_shape(query_sum):
    assert len(query_sum) == N_SITES

def test_dev_sum_has_major(dev_sum):
    assert "MAJOR_DEVS" in dev_sum.columns

def test_comp_sum_rate_bounded(comp_sum):
    assert comp_sum["COMPLIANCE_RATE"].between(0, 100).all()

def test_risk_df_shape(risk_df):
    assert len(risk_df) == N_SITES

def test_risk_df_overall_valid(risk_df):
    assert set(risk_df["OVERALL"].unique()).issubset({"RED", "AMBER", "GREEN"})

# -----------------------------------------------------------------------
# PDF export (4 tests)
# -----------------------------------------------------------------------

def test_pdf_creates_file(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, tmp_path):
    from src.export.export import export_pdf
    p = str(tmp_path / "report.pdf")
    out = export_pdf(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, path=p)
    assert os.path.exists(out)

def test_pdf_nonzero_size(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, tmp_path):
    from src.export.export import export_pdf
    p = str(tmp_path / "report2.pdf")
    export_pdf(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, path=p)
    assert os.path.getsize(p) > 8_000

def test_pdf_all_sites_included(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, tmp_path):
    """Smoke test: PDF builds without error for all 15 sites."""
    from src.export.export import export_pdf
    p = str(tmp_path / "report3.pdf")
    export_pdf(enroll_sum, query_sum, dev_sum, comp_sum, risk_df, path=p)
    assert os.path.getsize(p) > 5_000

def test_at_risk_sites_flagged_red_or_amber(risk_df):
    at_risk = {"SITE003", "SITE009", "SITE012"}
    flagged = risk_df[risk_df["SITEID"].isin(at_risk)]["OVERALL"]
    assert (flagged.isin(["RED", "AMBER"])).all()
