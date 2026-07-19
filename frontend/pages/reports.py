"""BhumiVolt AI — Professional Report Center"""
import streamlit as st
import pandas as pd
import requests
from datetime import datetime

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header


_REPORTS = [
    {
        "id": "energy_audit",
        "icon": "⚡",
        "title": "Monthly Energy Audit",
        "desc": "Complete energy consumption audit with household-level breakdowns, trend analysis, and efficiency scoring.",
        "tags": ["PDF", "Monthly"],
    },
    {
        "id": "demand_forecast",
        "icon": "📈",
        "title": "Forecast Report",
        "desc": "Prophet & XGBoost demand forecast with confidence intervals, seasonal patterns, and peak demand alerts.",
        "tags": ["PDF", "CSV"],
    },
    {
        "id": "carbon_footprint",
        "icon": "🌱",
        "title": "Carbon Footprint Report",
        "desc": "CO₂ emission analysis, equivalent trees offset, environmental score, and green energy recommendations.",
        "tags": ["PDF", "Green"],
    },
    {
        "id": "savings_recommendations",
        "icon": "💰",
        "title": "Recommendation Report",
        "desc": "AI-generated personalised saving recommendations with estimated £ savings and ROI calculations.",
        "tags": ["PDF", "AI"],
    },
    {
        "id": "anomaly_report",
        "icon": "🔍",
        "title": "Anomaly Detection Report",
        "desc": "Isolation Forest anomaly summary with severity classification, affected households, and action items.",
        "tags": ["PDF", "Alert"],
    },
    {
        "id": "weather_impact",
        "icon": "🌦",
        "title": "Weather Impact Report",
        "desc": "Temperature-energy correlation analysis, U-shape demand response curves, and seasonal impact factors.",
        "tags": ["PDF", "CSV"],
    },
]


def _render_report_card(report: dict) -> None:
    """Render a single report card with generate + download controls."""
    tag_html = " ".join(
        f'<span style="background:rgba(37,99,235,0.1);color:#60a5fa;border:1px solid rgba(37,99,235,0.2);'
        f'padding:2px 8px;border-radius:12px;font-size:0.68rem;font-weight:600;">{t}</span>'
        for t in report["tags"]
    )
    st.markdown(f"""
    <div class="report-card">
      <div class="report-card-icon">{report['icon']}</div>
      <div class="report-card-title">{report['title']}</div>
      <div class="report-card-desc">{report['desc']}</div>
      <div class="report-card-meta">{tag_html}</div>
    </div>
    """, unsafe_allow_html=True)

    btn_key = f"gen_{report['id']}"
    if st.button(f"Generate {report['title']}", key=btn_key, use_container_width=True):
        with st.spinner(f"Compiling {report['title']}…"):
            try:
                APIClient.request("GET", "report", params={"report_type": report["id"]})
                dl_url = f"http://localhost:8000/api/v1/report/download?type={report['id']}"
                r_pdf = requests.get(dl_url, headers=APIClient.get_headers(), timeout=30)
                if r_pdf.status_code == 200:
                    st.download_button(
                        label=f"📥 Download {report['title']}",
                        data=r_pdf.content,
                        file_name=f"bhumivolt_{report['id']}_{datetime.now().strftime('%Y%m%d')}.pdf",
                        mime="application/pdf",
                        key=f"dl_{report['id']}_{datetime.now().timestamp()}",
                        use_container_width=True,
                    )
                    st.success("Report ready!")
                else:
                    st.error("Backend returned an error. Check API logs.")
            except Exception as e:
                st.error(f"Failed to generate report: {str(e)}")


def show_reports_page() -> None:
    section_header(
        "Report Center",
        "Generate, download, and manage professional energy audit documents and data exports.",
        "📄",
    )

    # ── Report Cards Grid ─────────────────────────────────────────────────────
    row1 = st.columns(3)
    for col, report in zip(row1, _REPORTS[:3]):
        with col:
            _render_report_card(report)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    row2 = st.columns(3)
    for col, report in zip(row2, _REPORTS[3:]):
        with col:
            _render_report_card(report)

    st.markdown("---")

    # ── Generated Reports History ─────────────────────────────────────────────
    st.markdown("### 📂 Generated Reports History")

    history_data = [
        {"Report Name": "monthly_energy_audit_20260710.pdf", "Category": "Energy Audit", "Format": "PDF", "Size": "2.4 MB", "Status": "✅ Ready", "Created At": "2026-07-10 09:30"},
        {"Report Name": "demand_forecast_20260715.csv", "Category": "Forecast", "Format": "CSV", "Size": "145 KB", "Status": "✅ Ready", "Created At": "2026-07-15 14:15"},
        {"Report Name": "carbon_footprint_20260718.pdf", "Category": "Carbon", "Format": "PDF", "Size": "1.8 MB", "Status": "✅ Ready", "Created At": "2026-07-18 11:00"},
        {"Report Name": "anomaly_report_20260718.pdf", "Category": "Anomaly", "Format": "PDF", "Size": "0.9 MB", "Status": "✅ Ready", "Created At": "2026-07-18 12:30"},
    ]
    hist_df = pd.DataFrame(history_data)
    st.dataframe(hist_df, use_container_width=True, height=180)

    info_col, _ = st.columns([2, 1])
    with info_col:
        st.info(
            "Reports are compiled by the BhumiVolt AI backend and saved to the `reports/` directory. "
            "All PDFs are generated with ReportLab and include charts, tables, and AI summaries."
        )
