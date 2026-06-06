"""
simulate.py — Synthetic clinical data quality dataset

Generates:
  - Site-level enrollment and retention over 52 weeks
  - Data query log (open/resolved queries per site per week)
  - Protocol deviation records by category
  - Subject-level visit compliance data
"""

import numpy as np
import pandas as pd
from numpy.random import default_rng

N_SITES   = 15
N_WEEKS   = 52
N_SUBJECTS = 250
SEED      = 42

SITES = [f"SITE{i:03d}" for i in range(1, N_SITES + 1)]
REGIONS = {
    "SITE001": "NA", "SITE002": "NA", "SITE003": "NA", "SITE004": "NA", "SITE005": "EU",
    "SITE006": "EU", "SITE007": "EU", "SITE008": "EU", "SITE009": "EU", "SITE010": "APAC",
    "SITE011": "APAC", "SITE012": "APAC", "SITE013": "NA", "SITE014": "EU", "SITE015": "APAC",
}
TARGET_N = {s: int(t) for s, t in zip(SITES, [25,20,18,22,15,20,16,18,14,12,15,13,20,17,15])}

PDEV_CATEGORIES = [
    "Informed Consent",
    "Eligibility Criteria",
    "Visit Window",
    "Concomitant Medication",
    "Prohibited Procedure",
    "IP Handling",
    "AE Reporting",
]

AT_RISK = {"SITE003", "SITE009", "SITE012"}  # seeded poor performers


def simulate_enrollment(seed: int = SEED) -> pd.DataFrame:
    """Weekly cumulative enrollment and dropout per site."""
    rng = default_rng(seed)
    records = []
    for site in SITES:
        risk   = site in AT_RISK
        target = TARGET_N[site]
        enrolled = 0
        active   = 0
        for wk in range(1, N_WEEKS + 1):
            new = rng.poisson(target / 20 * (0.45 if risk else 1.0))
            enrolled = min(enrolled + new, target)
            # Dropout
            dropout_this_wk = rng.binomial(max(active, 0), 0.025 if risk else 0.008)
            active = max(enrolled - dropout_this_wk, 0)
            records.append({
                "SITEID":   site,
                "REGION":   REGIONS[site],
                "WEEK":     wk,
                "TARGET_N": target,
                "ENROLLED": enrolled,
                "ACTIVE":   min(active, enrolled),
                "RETENTION_RATE": round(min(active, enrolled) / max(enrolled, 1), 4),
            })
    return pd.DataFrame(records)


def simulate_queries(seed: int = SEED) -> pd.DataFrame:
    """Weekly data query log per site (open/resolved)."""
    rng = default_rng(seed)
    records = []
    for site in SITES:
        risk = site in AT_RISK
        open_queries = 0
        for wk in range(1, N_WEEKS + 1):
            new_queries   = rng.poisson(4 if risk else 1.5)
            resolved      = rng.binomial(open_queries, 0.5 if risk else 0.75)
            open_queries  = max(open_queries + new_queries - resolved, 0)
            cum_queries   = new_queries * wk  # approximation

            # Median days to resolve (higher = worse)
            median_days = rng.normal(18 if risk else 7, 3)

            records.append({
                "SITEID":        site,
                "REGION":        REGIONS[site],
                "WEEK":          wk,
                "NEW_QUERIES":   new_queries,
                "RESOLVED":      resolved,
                "OPEN_QUERIES":  open_queries,
                "MEDIAN_DAYS_TO_RESOLVE": round(max(median_days, 1), 1),
            })
    return pd.DataFrame(records)


def simulate_deviations(seed: int = SEED) -> pd.DataFrame:
    """Protocol deviation records by site, week, and category."""
    rng = default_rng(seed)
    records = []
    for site in SITES:
        risk = site in AT_RISK
        for wk in range(1, N_WEEKS + 1):
            n_devs = rng.poisson(1.5 if risk else 0.4)
            for _ in range(n_devs):
                cat = rng.choice(PDEV_CATEGORIES,
                                 p=[0.15,0.10,0.30,0.15,0.10,0.10,0.10])
                records.append({
                    "SITEID":    site,
                    "REGION":    REGIONS[site],
                    "WEEK":      wk,
                    "CATEGORY":  cat,
                    "MAJOR":     int(rng.random() < 0.20),
                })
    return pd.DataFrame(records)


def simulate_visit_compliance(seed: int = SEED) -> pd.DataFrame:
    """Subject-level visit compliance (on-time vs late vs missed)."""
    rng = default_rng(seed)
    visits = ["BASELINE", "WEEK4", "WEEK8", "WEEK12", "WEEK24", "WEEK52"]
    records = []
    subj_id = 1
    for site in SITES:
        risk = site in AT_RISK
        n    = TARGET_N[site]
        for _ in range(n):
            for vis in visits:
                p_miss = 0.15 if risk else 0.05
                p_late = 0.20 if risk else 0.08
                r = rng.random()
                if r < p_miss:
                    status = "MISSED"
                elif r < p_miss + p_late:
                    status = "LATE"
                else:
                    status = "ON_TIME"
                records.append({
                    "USUBJID": f"SUBJ{subj_id:04d}",
                    "SITEID":  site,
                    "VISIT":   vis,
                    "STATUS":  status,
                })
            subj_id += 1
    return pd.DataFrame(records)
