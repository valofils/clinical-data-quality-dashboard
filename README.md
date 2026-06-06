# Clinical Data Quality Dashboard

[![CI](https://github.com/valofils/clinical-data-quality-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/valofils/clinical-data-quality-dashboard/actions)
[![Python](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.x-FF4B4B)](https://streamlit.io/)

**Project 6 of 6** in a clinical pharma data science portfolio.

A multi-page Streamlit dashboard for monitoring clinical trial data quality across 15 sites, covering enrollment, data queries, protocol deviations, and visit compliance — with exportable PDF regulatory reports.

---

## Features

| Page | Content |
|---|---|
| **Overview** | Trial KPIs, site risk heatmap, composite risk score table |
| **Enrollment** | Cumulative enrollment curves, retention rates, enrollment vs target |
| **Data Queries** | Open query trends, resolution timeline, site status |
| **Protocol Deviations** | Site totals, major vs minor, category heatmap, weekly trend |
| **Visit Compliance** | On-time rates, visit-level status distribution |
| **Export Report** | One-click PDF generation + CSV downloads for all tables |

---

## Setup & Run

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

---

## Project Structure

```
clinical-data-quality-dashboard/
├── app.py                         # Streamlit multi-page dashboard
├── src/
│   ├── data/simulate.py           # 15-site synthetic data generator
│   ├── metrics/metrics.py         # KPI computation per domain
│   └── export/export.py           # ReportLab PDF export
└── tests/test_pipeline.py         # 30 pytest tests (data + metrics + PDF)
```

---

## Data Quality KPIs

| KPI Domain | Metric | RED Threshold |
|---|---|---|
| Enrollment | % of target enrolled | < 50% |
| Data Queries | Open queries | > 20 |
| Data Queries | Median days to resolve | > 14 days |
| Protocol Deviations | Total deviations | > 40 |
| Visit Compliance | On-time rate | < 70% |

At-risk sites (SITE003, SITE009, SITE012) are seeded with poor metrics for demonstration.

---

## Stack

`Python 3.10–3.12` · `Streamlit` · `Plotly` · `pandas` · `numpy` · `ReportLab`

---

## Portfolio

| # | Project | Skills |
|---|---|---|
| 1 | [CDISC SDTM & ADaM Builder](https://github.com/valofils/cdisc-sdtm-adam-builder) | SDTM, ADaM, define.xml |
| 2 | [TLF Automation Engine](https://github.com/valofils/tlf-automation-engine) | Tables, listings, figures |
| 3 | [Clinical Trial Statistical Analysis](https://github.com/valofils/clinical-trial-statistical-analysis) | MMRM, survival, Cox |
| 4 | [RBQM Clinical Trials](https://github.com/valofils/rbqm-clinical-trials) | KRIs, QTLs, SPC |
| 5 | [Patient Outcomes ML](https://github.com/valofils/patient-outcomes-ml) | XGBoost, SHAP |
| **6** | **Clinical Data Quality Dashboard** ← you are here | Streamlit, Plotly, PDF |
