"""
metrics.py — Compute dashboard KPIs from raw simulated data
"""

import pandas as pd
import numpy as np


def enrollment_summary(enroll_df: pd.DataFrame) -> pd.DataFrame:
    """Latest snapshot per site: enrolled, active, % of target, retention."""
    latest = enroll_df.groupby("SITEID").last().reset_index()
    latest["PCT_TARGET"] = (latest["ENROLLED"] / latest["TARGET_N"] * 100).round(1)
    latest["STATUS"] = latest["PCT_TARGET"].apply(
        lambda x: "RED" if x < 50 else ("AMBER" if x < 75 else "GREEN")
    )
    return latest[["SITEID", "REGION", "TARGET_N", "ENROLLED", "ACTIVE",
                   "RETENTION_RATE", "PCT_TARGET", "STATUS"]]


def query_summary(query_df: pd.DataFrame) -> pd.DataFrame:
    """Latest open queries and median resolution days per site."""
    latest = query_df.groupby("SITEID").last().reset_index()
    latest["QUERY_STATUS"] = latest["OPEN_QUERIES"].apply(
        lambda x: "RED" if x > 20 else ("AMBER" if x > 10 else "GREEN")
    )
    return latest[["SITEID", "REGION", "OPEN_QUERIES",
                   "MEDIAN_DAYS_TO_RESOLVE", "QUERY_STATUS"]]


def deviation_summary(dev_df: pd.DataFrame) -> pd.DataFrame:
    """Total and major deviations per site, with category breakdown."""
    total = dev_df.groupby("SITEID").size().rename("TOTAL_DEVS")
    major = dev_df[dev_df["MAJOR"] == 1].groupby("SITEID").size().rename("MAJOR_DEVS")
    by_cat = dev_df.groupby(["SITEID", "CATEGORY"]).size().unstack(fill_value=0)
    df = pd.concat([total, major], axis=1).fillna(0).astype(int).reset_index()
    df = df.merge(by_cat.reset_index(), on="SITEID", how="left")
    df["DEV_STATUS"] = df["TOTAL_DEVS"].apply(
        lambda x: "RED" if x > 40 else ("AMBER" if x > 20 else "GREEN")
    )
    return df


def visit_compliance_summary(visit_df: pd.DataFrame) -> pd.DataFrame:
    """On-time, late, missed visit rates per site."""
    counts = visit_df.groupby(["SITEID", "STATUS"]).size().unstack(fill_value=0)
    for col in ["ON_TIME", "LATE", "MISSED"]:
        if col not in counts.columns:
            counts[col] = 0
    counts["TOTAL"] = counts.sum(axis=1)
    counts["COMPLIANCE_RATE"] = (counts["ON_TIME"] / counts["TOTAL"] * 100).round(1)
    counts["COMP_STATUS"] = counts["COMPLIANCE_RATE"].apply(
        lambda x: "RED" if x < 70 else ("AMBER" if x < 85 else "GREEN")
    )
    return counts.reset_index()[["SITEID", "ON_TIME", "LATE", "MISSED",
                                  "COMPLIANCE_RATE", "COMP_STATUS"]]


def overall_risk_score(enroll_sum, query_sum, dev_sum, comp_sum) -> pd.DataFrame:
    """Composite site risk score across all 4 KPI domains."""
    color_score = {"GREEN": 0, "AMBER": 1, "RED": 2}
    df = enroll_sum[["SITEID", "REGION", "STATUS"]].rename(columns={"STATUS": "ENROLL_STATUS"})
    df = df.merge(query_sum[["SITEID", "QUERY_STATUS"]], on="SITEID")
    df = df.merge(dev_sum[["SITEID", "DEV_STATUS"]], on="SITEID")
    df = df.merge(comp_sum[["SITEID", "COMP_STATUS"]], on="SITEID")

    df["RISK_SCORE"] = (
        df["ENROLL_STATUS"].map(color_score)
        + df["QUERY_STATUS"].map(color_score)
        + df["DEV_STATUS"].map(color_score)
        + df["COMP_STATUS"].map(color_score)
    )
    df["OVERALL"] = df["RISK_SCORE"].apply(
        lambda s: "RED" if s >= 5 else ("AMBER" if s >= 2 else "GREEN")
    )
    return df.sort_values("RISK_SCORE", ascending=False).reset_index(drop=True)
