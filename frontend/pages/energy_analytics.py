"""BhumiVolt AI — Energy Consumption Analytics Page"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header, kpi_card, plotly_dark_layout


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_weather_analysis(_token: str) -> dict:
    return APIClient.get_weather_analysis()


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_households(_token: str) -> list:
    return APIClient.get_households()


def show_energy_analytics_page() -> None:
    section_header(
        "Energy Consumption Analytics",
        "Deep-dive into historical consumption patterns, distribution analysis, and weather-energy correlations.",
        "📊",
    )

    token = st.session_state.get("jwt_token", "")

    # ── Page Filters ───────────────────────────────────────────────────────────
    st.markdown('<div class="card">', unsafe_allow_html=True)
    fil_col1, fil_col2, fil_col3 = st.columns(3)
    with fil_col1:
        try:
            households = _fetch_households(token)
            household_id = st.selectbox("Household", options=households[:50] if households else ["MAC000131"], key="ea_household")
        except Exception:
            household_id = st.text_input("Household LCLid", value="MAC000131", key="ea_household")
    with fil_col2:
        date_range = st.selectbox("Date Range", ["Last 30 Days", "Last 90 Days", "Last 6 Months", "Last Year"], key="ea_range")
    with fil_col3:
        aggregation = st.selectbox("Aggregation", ["Daily", "Weekly", "Monthly"], key="ea_agg")
    st.markdown("</div>", unsafe_allow_html=True)

    # ── Fetch analytics data ──────────────────────────────────────────────────
    with st.spinner("Analysing energy patterns…"):
        try:
            analysis = _fetch_weather_analysis(token)
            summary = analysis.get("summary_statistics", {})
            corr_mat = analysis.get("correlation_matrix", {})
        except Exception:
            summary = {}
            corr_mat = {}

    # ── Generate sample data ──────────────────────────────────────────────────
    n_days = {"Last 30 Days": 30, "Last 90 Days": 90, "Last 6 Months": 180, "Last Year": 365}.get(date_range, 90)
    rng = np.random.default_rng(42)
    dates = [datetime.now() - timedelta(days=i) for i in range(n_days, 0, -1)]
    consumption = [10.0 + 4.0 * np.sin(i / 7.0) + (1.5 if i % 7 in [5, 6] else 0.0) + rng.normal(0, 1.0) for i in range(n_days)]

    df = pd.DataFrame({"Date": dates, "Daily Consumption (kWh)": consumption})
    df["Rolling Average (7-day)"] = df["Daily Consumption (kWh)"].rolling(window=7, min_periods=1).mean()
    df["Day of Week"] = pd.to_datetime(df["Date"]).dt.day_name()
    df["Month"] = pd.to_datetime(df["Date"]).dt.strftime("%b")

    avg_c = np.mean(consumption)
    max_c = np.max(consumption)
    min_c = np.min(consumption)
    std_c = np.std(consumption)

    # ── KPI Row ───────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(kpi_card("Average Daily", f"{avg_c:.1f} kWh", f"Over {n_days} days", "neutral", "📊", "#2563eb"), unsafe_allow_html=True)
    with k2:
        st.markdown(kpi_card("Peak Demand", f"{max_c:.1f} kWh", "Maximum recorded", "warn", "🔺", "#f59e0b"), unsafe_allow_html=True)
    with k3:
        st.markdown(kpi_card("Minimum Load", f"{min_c:.1f} kWh", "Lowest recorded", "up", "🔻", "#10b981"), unsafe_allow_html=True)
    with k4:
        st.markdown(kpi_card("Volatility (σ)", f"{std_c:.2f} kWh", "Standard deviation", "neutral", "📉", "#8b5cf6"), unsafe_allow_html=True)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ── Main Timeseries Chart ─────────────────────────────────────────────────
    st.markdown("#### 📈 Daily Consumption & 7-Day Rolling Average")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["Date"], y=df["Daily Consumption (kWh)"],
        name="Daily Load", marker_color="rgba(37,99,235,0.35)",
    ))
    fig.add_trace(go.Scatter(
        x=df["Date"], y=df["Rolling Average (7-day)"],
        name="7-Day Rolling Mean",
        line=dict(color="#ec4899", width=2.5),
        mode="lines",
    ))
    fig.update_layout(**plotly_dark_layout(
        height=320,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    st.plotly_chart(fig, use_container_width=True)

    # ── Chart Grid ────────────────────────────────────────────────────────────
    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("#### 📊 Consumption Distribution")
        fig_dist = px.histogram(
            df, x="Daily Consumption (kWh)", nbins=30,
            color_discrete_sequence=["#38bdf8"],
        )
        fig_dist.add_vline(x=avg_c, line_dash="dot", line_color="#f59e0b", annotation_text=f"Avg: {avg_c:.1f}")
        fig_dist.update_layout(**plotly_dark_layout(height=280, margin=dict(l=10, r=10, t=10, b=10)))
        st.plotly_chart(fig_dist, use_container_width=True)

    with chart2:
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        st.markdown("#### 📅 Weekly Usage Profile")
        fig_week = px.box(
            df, x="Day of Week", y="Daily Consumption (kWh)",
            category_orders={"Day of Week": day_order},
            color_discrete_sequence=["#6366f1"],
        )
        fig_week.update_layout(**plotly_dark_layout(height=280, margin=dict(l=10, r=10, t=10, b=10)))
        st.plotly_chart(fig_week, use_container_width=True)

    # ── Monthly Aggregation Chart ─────────────────────────────────────────────
    if n_days >= 60:
        st.markdown("#### 📆 Monthly Consumption Aggregation")
        df["Month_dt"] = pd.to_datetime(df["Date"]).dt.to_period("M").astype(str)
        monthly_agg = df.groupby("Month_dt")["Daily Consumption (kWh)"].agg(["sum", "mean"]).reset_index()
        monthly_agg.columns = ["Month", "Total (kWh)", "Average (kWh)"]
        fig_monthly = go.Figure()
        fig_monthly.add_trace(go.Bar(x=monthly_agg["Month"], y=monthly_agg["Total (kWh)"], name="Total kWh", marker_color="rgba(37,99,235,0.45)"))
        fig_monthly.add_trace(go.Scatter(x=monthly_agg["Month"], y=monthly_agg["Average (kWh)"], name="Daily Avg", line=dict(color="#10b981", width=2.5), yaxis="y2"))
        fig_monthly.update_layout(**plotly_dark_layout(
            height=280,
            yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(color="#10b981"), zeroline=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        ))
        st.plotly_chart(fig_monthly, use_container_width=True)

    # ── Correlation Matrix ─────────────────────────────────────────────────────
    if corr_mat:
        st.markdown("#### 🔗 Variable Correlation Matrix")
        corr_df = pd.DataFrame(corr_mat)
        fig_corr = px.imshow(
            corr_df,
            color_continuous_scale="RdBu_r",
            zmin=-1.0, zmax=1.0,
            text_auto=".2f",
        )
        fig_corr.update_layout(**plotly_dark_layout(height=300))
        st.plotly_chart(fig_corr, use_container_width=True)
    else:
        st.info("Correlation matrix will populate once database tables are seeded with weather data.")
