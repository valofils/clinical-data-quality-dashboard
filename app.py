"""
app.py — Clinical Data Quality Dashboard (Streamlit)

Run:
    streamlit run app.py

Pages (sidebar):
  1. Overview          — trial-level KPIs + site risk heatmap
  2. Enrollment        — enrollment curves + retention per site
  3. Data Queries      — open queries, resolution timeline
  4. Protocol Deviations — deviation counts by site and category
  5. Visit Compliance  — compliance rates per site and visit
  6. Export Report     — generate downloadable PDF

All data is synthetic (generated on first load and cached).
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Clinical Data Quality Dashboard",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: #f0f2f6; border-radius: 8px; padding: 12px 16px;
        border-left: 4px solid #2166ac;
    }
    .status-red   { color: #d6281f; font-weight: bold; }
    .status-amber { color: #e68a00; font-weight: bold; }
    .status-green { color: #2e8b4a; font-weight: bold; }
    h1 { font-size: 1.6rem !important; }
</style>
""", unsafe_allow_html=True)

STATUS_PALETTE = {"RED": "#d6281f", "AMBER": "#f4a11d", "GREEN": "#2e8b4a"}

# ── Data loading (cached) ─────────────────────────────────────────────────────

@st.cache_data
def load_data():
    from src.data.simulate import simulate_enrollment, simulate_queries, simulate_deviations, simulate_visit_compliance
    from src.metrics.metrics import enrollment_summary, query_summary, deviation_summary, visit_compliance_summary, overall_risk_score

    enroll_df = simulate_enrollment()
    query_df  = simulate_queries()
    dev_df    = simulate_deviations()
    visit_df  = simulate_visit_compliance()

    enroll_sum = enrollment_summary(enroll_df)
    query_sum  = query_summary(query_df)
    dev_sum    = deviation_summary(dev_df)
    comp_sum   = visit_compliance_summary(visit_df)
    risk_df    = overall_risk_score(enroll_sum, query_sum, dev_sum, comp_sum)

    return {
        "enroll_df":  enroll_df,
        "query_df":   query_df,
        "dev_df":     dev_df,
        "visit_df":   visit_df,
        "enroll_sum": enroll_sum,
        "query_sum":  query_sum,
        "dev_sum":    dev_sum,
        "comp_sum":   comp_sum,
        "risk_df":    risk_df,
    }


data = load_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.title("🧬 Clinical DQ Dashboard")
st.sidebar.markdown("**Protocol:** DRUG-A-Ph3-001")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigate",
    ["Overview", "Enrollment", "Data Queries", "Protocol Deviations", "Visit Compliance", "Export Report"],
)

# Region / site filters
all_regions = ["All"] + sorted(data["enroll_sum"]["REGION"].unique().tolist())
sel_region  = st.sidebar.selectbox("Filter by Region", all_regions)

all_sites = data["enroll_sum"]["SITEID"].tolist()
if sel_region != "All":
    all_sites = data["enroll_sum"][data["enroll_sum"]["REGION"] == sel_region]["SITEID"].tolist()
sel_sites = st.sidebar.multiselect("Filter by Site", all_sites, default=all_sites)

if not sel_sites:
    sel_sites = all_sites

st.sidebar.markdown("---")
st.sidebar.caption("Data: synthetic (ICH E6 R3 aligned)")


# ── Helper ────────────────────────────────────────────────────────────────────
def filter_df(df, site_col="SITEID"):
    return df[df[site_col].isin(sel_sites)]


def status_badge(status):
    cls = {"RED": "status-red", "AMBER": "status-amber", "GREEN": "status-green"}.get(status, "")
    return f'<span class="{cls}">{status}</span>'


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Overview
# ═══════════════════════════════════════════════════════════════════════════════
if page == "Overview":
    st.title("Trial Overview — Data Quality Dashboard")

    risk_df    = filter_df(data["risk_df"])
    enroll_sum = filter_df(data["enroll_sum"])

    # KPI row
    col1, col2, col3, col4, col5 = st.columns(5)
    total_enrolled = enroll_sum["ENROLLED"].sum()
    total_target   = enroll_sum["TARGET_N"].sum()
    n_red   = (risk_df["OVERALL"] == "RED").sum()
    n_amber = (risk_df["OVERALL"] == "AMBER").sum()
    n_green = (risk_df["OVERALL"] == "GREEN").sum()
    avg_retention = enroll_sum["RETENTION_RATE"].mean() * 100

    col1.metric("Sites",          len(risk_df))
    col2.metric("Enrolled / Target", f"{total_enrolled} / {total_target}",
                f"{total_enrolled/total_target*100:.0f}%")
    col3.metric("Avg Retention",  f"{avg_retention:.1f}%")
    col4.metric("🔴 RED Sites",    n_red)
    col5.metric("🟡 AMBER Sites",  n_amber)

    st.markdown("---")

    # Site risk heatmap
    st.subheader("Site Risk Heatmap")
    kpi_cols = ["ENROLL_STATUS", "QUERY_STATUS", "DEV_STATUS", "COMP_STATUS"]
    kpi_labels = ["Enrollment", "Queries", "Deviations", "Compliance"]
    color_map = {"GREEN": 0, "AMBER": 1, "RED": 2}

    matrix = risk_df[kpi_cols].map(lambda x: color_map.get(x, 0))
    fig_heat = go.Figure(go.Heatmap(
        z=matrix.values,
        x=kpi_labels,
        y=risk_df["SITEID"].tolist(),
        colorscale=[[0, "#2e8b4a"], [0.5, "#f4a11d"], [1, "#d6281f"]],
        zmin=0, zmax=2,
        text=risk_df[kpi_cols].values,
        texttemplate="%{text}",
        showscale=False,
    ))
    fig_heat.update_layout(height=max(300, len(risk_df) * 28), margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_heat, use_container_width=True)

    # Risk summary table
    st.subheader("Site Risk Summary")
    display = risk_df[["SITEID", "REGION", "ENROLL_STATUS", "QUERY_STATUS",
                        "DEV_STATUS", "COMP_STATUS", "RISK_SCORE", "OVERALL"]].copy()

    def color_status(val):
        c = {"RED": "background-color:#f8d7da", "AMBER": "background-color:#fff3cd",
             "GREEN": "background-color:#d4edda"}.get(val, "")
        return c

    st.dataframe(
        display.style.applymap(color_status,
            subset=["ENROLL_STATUS", "QUERY_STATUS", "DEV_STATUS", "COMP_STATUS", "OVERALL"]),
        use_container_width=True, height=420,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Enrollment
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Enrollment":
    st.title("Enrollment & Retention")

    enroll_df  = filter_df(data["enroll_df"])
    enroll_sum = filter_df(data["enroll_sum"])

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Cumulative Enrollment by Site")
        fig = px.line(
            enroll_df, x="WEEK", y="ENROLLED", color="SITEID",
            labels={"ENROLLED": "Enrolled Subjects", "WEEK": "Week"},
        )
        fig.update_layout(height=380, legend=dict(font=dict(size=9)))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Retention Rate by Site (Latest Week)")
        fig2 = px.bar(
            enroll_sum.sort_values("RETENTION_RATE"),
            x="RETENTION_RATE", y="SITEID", orientation="h",
            color="STATUS",
            color_discrete_map=STATUS_PALETTE,
            labels={"RETENTION_RATE": "Retention Rate", "SITEID": ""},
        )
        fig2.update_layout(height=380, showlegend=True)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Enrollment vs Target")
    fig3 = go.Figure()
    for _, row in enroll_sum.iterrows():
        color = STATUS_PALETTE.get(row["STATUS"], "grey")
        fig3.add_trace(go.Bar(
            name=row["SITEID"], x=[row["SITEID"]],
            y=[row["ENROLLED"]], marker_color=color,
        ))
        fig3.add_trace(go.Scatter(
            x=[row["SITEID"]], y=[row["TARGET_N"]],
            mode="markers", marker=dict(symbol="line-ew-open", size=14, color="black", line=dict(width=2)),
            showlegend=False,
        ))
    fig3.update_layout(barmode="group", height=350, showlegend=False,
                       yaxis_title="Subjects", xaxis_title="Site")
    st.plotly_chart(fig3, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Data Queries
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Data Queries":
    st.title("Data Query Resolution")

    query_df  = filter_df(data["query_df"])
    query_sum = filter_df(data["query_sum"])

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Open Queries Over Time")
        fig = px.line(
            query_df, x="WEEK", y="OPEN_QUERIES", color="SITEID",
            labels={"OPEN_QUERIES": "Open Queries", "WEEK": "Week"},
        )
        fig.add_hline(y=10, line_dash="dot", line_color="orange", annotation_text="AMBER (10)")
        fig.add_hline(y=20, line_dash="dot", line_color="red",    annotation_text="RED (20)")
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Median Days to Resolve (Latest)")
        fig2 = px.bar(
            query_sum.sort_values("MEDIAN_DAYS_TO_RESOLVE", ascending=False),
            x="SITEID", y="MEDIAN_DAYS_TO_RESOLVE",
            color="QUERY_STATUS", color_discrete_map=STATUS_PALETTE,
            labels={"MEDIAN_DAYS_TO_RESOLVE": "Median Days", "SITEID": "Site"},
        )
        fig2.add_hline(y=14, line_dash="dot", line_color="orange")
        fig2.update_layout(height=380)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Query Summary Table")
    st.dataframe(query_sum.style.applymap(
        lambda v: "background-color:#f8d7da" if v=="RED" else ("background-color:#fff3cd" if v=="AMBER" else "background-color:#d4edda"),
        subset=["QUERY_STATUS"]
    ), use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — Protocol Deviations
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Protocol Deviations":
    st.title("Protocol Deviations")

    dev_df  = filter_df(data["dev_df"])
    dev_sum = filter_df(data["dev_sum"])

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Total Deviations by Site")
        fig = px.bar(
            dev_sum.sort_values("TOTAL_DEVS", ascending=False),
            x="SITEID", y=["MAJOR_DEVS", "TOTAL_DEVS"],
            labels={"value": "Count", "SITEID": "Site", "variable": "Type"},
            barmode="overlay", color_discrete_map={"MAJOR_DEVS": "#d6281f", "TOTAL_DEVS": "#4393c3"},
        )
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Deviation Category Breakdown")
        from src.data.simulate import PDEV_CATEGORIES
        cat_cols = [c for c in dev_sum.columns if c in PDEV_CATEGORIES]
        if cat_cols:
            cat_data = dev_sum[["SITEID"] + cat_cols].set_index("SITEID")
            fig2 = px.imshow(
                cat_data, color_continuous_scale="Reds",
                labels=dict(x="Category", y="Site", color="Count"),
            )
            fig2.update_layout(height=380)
            st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Weekly Deviation Trend")
    weekly = dev_df.groupby(["WEEK", "SITEID"]).size().reset_index(name="N_DEVS")
    fig3 = px.line(weekly, x="WEEK", y="N_DEVS", color="SITEID",
                   labels={"N_DEVS": "Deviations", "WEEK": "Week"})
    fig3.update_layout(height=320)
    st.plotly_chart(fig3, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — Visit Compliance
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Visit Compliance":
    st.title("Visit Compliance")

    visit_df  = filter_df(data["visit_df"])
    comp_sum  = filter_df(data["comp_sum"])

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Compliance Rate by Site")
        fig = px.bar(
            comp_sum.sort_values("COMPLIANCE_RATE"),
            x="COMPLIANCE_RATE", y="SITEID", orientation="h",
            color="COMP_STATUS", color_discrete_map=STATUS_PALETTE,
            labels={"COMPLIANCE_RATE": "On-Time Rate (%)", "SITEID": ""},
        )
        fig.add_vline(x=85, line_dash="dot", line_color="orange")
        fig.add_vline(x=70, line_dash="dot", line_color="red")
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Visit Status Distribution (All Sites)")
        status_counts = visit_df["STATUS"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        fig2 = px.pie(
            status_counts, names="Status", values="Count",
            color="Status",
            color_discrete_map={"ON_TIME": "#2e8b4a", "LATE": "#f4a11d", "MISSED": "#d6281f"},
        )
        fig2.update_layout(height=380)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Compliance by Visit Window")
    visit_order = ["BASELINE", "WEEK4", "WEEK8", "WEEK12", "WEEK24", "WEEK52"]
    by_visit = visit_df.groupby(["VISIT", "STATUS"]).size().unstack(fill_value=0).reset_index()
    by_visit["VISIT"] = pd.Categorical(by_visit["VISIT"], categories=visit_order, ordered=True)
    by_visit = by_visit.sort_values("VISIT")
    for col in ["ON_TIME", "LATE", "MISSED"]:
        if col not in by_visit:
            by_visit[col] = 0
    by_visit["TOTAL"] = by_visit[["ON_TIME", "LATE", "MISSED"]].sum(axis=1)
    by_visit["ON_TIME_PCT"] = (by_visit["ON_TIME"] / by_visit["TOTAL"] * 100).round(1)

    fig3 = px.bar(by_visit, x="VISIT", y=["ON_TIME", "LATE", "MISSED"],
                  color_discrete_map={"ON_TIME": "#2e8b4a", "LATE": "#f4a11d", "MISSED": "#d6281f"},
                  labels={"value": "Subjects", "VISIT": "Visit"}, barmode="stack")
    fig3.update_layout(height=320)
    st.plotly_chart(fig3, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — Export Report
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Export Report":
    st.title("Export Regulatory-Ready Report")
    st.markdown(
        "Generate a PDF data quality report covering all 15 sites across all KPI domains. "
        "Suitable for sponsor review and regulatory inspection readiness."
    )

    col1, col2 = st.columns([1, 2])
    with col1:
        if st.button("📄 Generate PDF Report", type="primary"):
            from src.export.export import export_pdf
            import tempfile, os
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                path = tmp.name
            export_pdf(
                data["enroll_sum"], data["query_sum"],
                data["dev_sum"], data["comp_sum"], data["risk_df"],
                path=path,
            )
            with open(path, "rb") as f:
                pdf_bytes = f.read()
            os.unlink(path)
            st.download_button(
                "⬇️ Download PDF",
                data=pdf_bytes,
                file_name="data_quality_report.pdf",
                mime="application/pdf",
            )

    with col2:
        st.markdown("""
**Report contents:**
- Overall site risk summary (all KPI domains)
- Enrollment vs target table
- Data query resolution status
- Protocol deviation counts (total + major)
- Visit compliance rates
""")

    st.markdown("---")
    st.subheader("Export Data Tables (CSV)")
    exports = {
        "Site Risk Summary": data["risk_df"],
        "Enrollment Summary": data["enroll_sum"],
        "Query Summary": data["query_sum"],
        "Deviation Summary": data["dev_sum"][["SITEID", "TOTAL_DEVS", "MAJOR_DEVS", "DEV_STATUS"]],
        "Compliance Summary": data["comp_sum"],
    }
    for label, df in exports.items():
        csv = df.to_csv(index=False).encode()
        st.download_button(f"⬇️ {label} (CSV)", data=csv,
                           file_name=f"{label.lower().replace(' ','_')}.csv",
                           mime="text/csv")
