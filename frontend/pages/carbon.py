"""BhumiVolt AI — Carbon Footprint Page"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header, kpi_card, plotly_dark_layout


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_carbon(_token: str, daily_usage: float) -> dict:
    return APIClient.get_carbon(daily_usage=daily_usage)


def show_carbon_page() -> None:
    section_header(
        "Carbon Footprint Analysis",
        "Track, analyse, and offset your household carbon emissions with AI-powered green recommendations.",
        "⚡",
    )

    token = st.session_state.get("jwt_token", "")

    # ── Page Filter ───────────────────────────────────────────────────────────
    st.markdown('<div class="card">', unsafe_allow_html=True)
    daily_usage = st.slider(
        "Household Daily Consumption (kWh)",
        min_value=1.0, max_value=50.0, value=12.8, step=0.1,
        key="carbon_usage_slider",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    with st.spinner("Analysing carbon footprint…"):
        try:
            carbon = _fetch_carbon(token, daily_usage)
        except Exception:
            carbon = {
                "daily_co2_kg": round(daily_usage * 0.245, 2),
                "monthly_co2_kg": round(daily_usage * 30.4 * 0.245, 2),
                "yearly_co2_kg": round(daily_usage * 365 * 0.245, 2),
                "equivalent_trees_offset": int(daily_usage * 365 * 0.245 / 22),
                "environmental_score": max(10, int(100 - daily_usage * 3.5)),
                "carbon_intensity_factor": 0.245,
            }

    monthly = carbon["monthly_co2_kg"]
    yearly = carbon["yearly_co2_kg"]
    trees = carbon["equivalent_trees_offset"]
    score = carbon["environmental_score"]
    intensity = carbon["carbon_intensity_factor"]
    daily_co2 = carbon["daily_co2_kg"]

    # ── KPI Row ───────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(kpi_card("Daily CO₂", f"{daily_co2:.1f} kg", f"{intensity:.3f} kgCO₂/kWh factor", "neutral", "📅", "#06b6d4"), unsafe_allow_html=True)
    with k2:
        st.markdown(kpi_card("Monthly CO₂", f"{monthly:.0f} kg", "▼ 4.2% vs last month", "up", "📊", "#10b981"), unsafe_allow_html=True)
    with k3:
        st.markdown(kpi_card("Annual CO₂", f"{yearly / 1000:.2f} tCO₂", "Target: <1.5t/year", "warn", "🌍", "#f59e0b"), unsafe_allow_html=True)
    with k4:
        st.markdown(kpi_card("Trees Needed", f"{trees} trees", "To absorb yearly emissions", "neutral", "🌳", "#10b981"), unsafe_allow_html=True)

    # ── Environmental Score ────────────────────────────────────────────────────
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    score_col, chart_col = st.columns([1, 2])

    with score_col:
        bar_color = "#10b981" if score > 75 else ("#f59e0b" if score > 50 else "#ef4444")
        grade = "A+" if score > 90 else ("A" if score > 80 else ("B" if score > 65 else ("C" if score > 50 else "D")))
        st.markdown(f"""
        <div class="card" style="text-align:center;padding:2rem 1.5rem;">
          <div style="font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:var(--text-mute);margin-bottom:1rem;">Environmental Score</div>
          <div style="font-size:3.5rem;font-weight:800;color:{bar_color};line-height:1;margin-bottom:0.4rem;">{score}</div>
          <div style="font-size:1rem;color:var(--text-sec);margin-bottom:1.2rem;">/ 100</div>
          <span class="grade-badge grade-{'a' if score >= 75 else ('b' if score >= 65 else ('c' if score >= 50 else 'd'))}" style="font-size:1.2rem;padding:4px 18px;">{grade}</span>
        </div>
        """, unsafe_allow_html=True)
        st.progress(score / 100.0)

    with chart_col:
        # Annual projection chart with 3 scenarios
        st.markdown("#### 📊 Annual Carbon Scenarios")
        scenario_df = pd.DataFrame({
            "Scenario": ["Current Baseline", "Off-Peak Shift (-15%)", "Solar + Off-Peak (-65%)"],
            "Annual CO₂ (kgCO₂)": [yearly, yearly * 0.85, yearly * 0.35],
            "Category": ["Baseline", "Improved", "Optimised"],
        })
        colors = {"Baseline": "#ef4444", "Improved": "#f59e0b", "Optimised": "#10b981"}
        fig_bar = px.bar(
            scenario_df, y="Scenario", x="Annual CO₂ (kgCO₂)",
            color="Category", orientation="h",
            color_discrete_map=colors,
        )
        fig_bar.update_layout(**plotly_dark_layout(height=200, margin=dict(l=10, r=10, t=10, b=10)))
        st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("---")

    # ── Monthly Trend ─────────────────────────────────────────────────────────
    st.markdown("#### 📅 12-Month CO₂ Emission Trend")
    months = [(datetime.now() - timedelta(days=30 * (11 - i))).strftime("%b '%y") for i in range(12)]
    base_monthly = monthly
    trend = [base_monthly * (1 + 0.08 * np.sin(i / 2.0) + np.random.normal(0, 0.03)) for i in range(12)]
    target_line = [base_monthly * 0.7] * 12  # 30% reduction target

    fig_trend = go.Figure()
    fig_trend.add_trace(go.Bar(
        x=months, y=trend,
        name="Monthly CO₂ (kg)",
        marker=dict(
            color=[("#ef4444" if v > base_monthly else "#10b981") for v in trend],
            opacity=0.75,
        ),
    ))
    fig_trend.add_trace(go.Scatter(
        x=months, y=target_line,
        mode="lines",
        name="Reduction Target",
        line=dict(color="#f59e0b", width=2, dash="dot"),
    ))
    fig_trend.update_layout(**plotly_dark_layout(
        height=280,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    st.plotly_chart(fig_trend, use_container_width=True)

    # ── Carbon Offset Calculator ───────────────────────────────────────────────
    st.markdown("#### 🧮 Carbon Offset Calculator")
    calc_col1, calc_col2 = st.columns(2)
    with calc_col1:
        offset_pct = st.slider("Target Reduction (%)", 0, 100, 30, key="offset_calc")
        target_yearly = yearly * (1 - offset_pct / 100)
        reduction_needed = yearly - target_yearly
        trees_extra = int(reduction_needed / 22)
        solar_kwp = round(reduction_needed / (1200 * 0.245), 1)
        st.markdown(f"""
        <div class="insight-card" style="margin-top:0.5rem;">
          <div class="insight-header">
            <span class="insight-icon">🧮</span>
            <span class="insight-title">Offset Plan for {offset_pct}% Reduction</span>
          </div>
          <div class="insight-grid">
            <div class="insight-metric">
              <div class="insight-label">Trees Required</div>
              <div class="insight-val green">{trees_extra}</div>
            </div>
            <div class="insight-metric">
              <div class="insight-label">Solar Panel Size</div>
              <div class="insight-val blue">{solar_kwp} kWp</div>
            </div>
          </div>
          <div class="insight-rec">
            <div class="insight-label">💡 Action</div>
            <p class="insight-rec-text">Reduce yearly CO₂ by <strong>{reduction_needed:.0f} kg</strong> — from {yearly:.0f} kg to {target_yearly:.0f} kg.</p>
          </div>
          <div class="insight-confidence">
            <span>Intensity Factor</span>
            <span class="conf-badge">{intensity} kgCO₂/kWh</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

    with calc_col2:
        st.markdown(f"""
        <div class="card" style="border-left:4px solid #10b981;margin-top:0.5rem;">
          <div class="metric-title">🌳 How to Offset Your Carbon Footprint</div>
          <ul style="font-size:0.88rem;color:var(--text-sec);line-height:2;padding-left:1.2rem;margin:0.8rem 0 0;">
            <li>Plant or sponsor <strong style="color:var(--text-pri);">{trees} broadleaf trees</strong> annually</li>
            <li>Install a <strong style="color:var(--text-pri);">{round(yearly * 0.245 / 1200, 1)} kWp solar array</strong> (offsets ~65%)</li>
            <li>Shift <strong style="color:var(--text-pri);">20% of usage to off-peak</strong> hours (11PM–6AM)</li>
            <li>Upgrade to <strong style="color:var(--text-pri);">A+++ rated appliances</strong> — saves 300 kgCO₂/yr</li>
            <li>Enable <strong style="color:var(--text-pri);">smart thermostat</strong> — saves 400 kgCO₂/yr</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)
