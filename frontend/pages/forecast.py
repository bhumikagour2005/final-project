"""BhumiVolt AI — Forecast Page"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header, kpi_card, plotly_dark_layout


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_forecast(_token: str, horizon: int) -> list:
    return APIClient.get_forecast(horizon_days=horizon)


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_model_history(_token: str) -> list:
    return APIClient.get_model_history()


def show_forecast_page() -> None:
    section_header(
        "Energy Demand Forecasting",
        "AI-powered demand projections using Prophet, XGBoost, and Random Forest ensemble.",
        "📈",
    )

    token = st.session_state.get("jwt_token", "")

    # ── Page-level Filters ────────────────────────────────────────────────────
    st.markdown('<div class="card">', unsafe_allow_html=True)
    fil_col1, fil_col2 = st.columns([3, 1])
    with fil_col1:
        horizon = st.selectbox("Forecast Horizon (Days)", [7, 14, 30, 90, 180], index=2, key="fc_horizon")
        model_type = "Prophet (Time Series)"
    with fil_col2:
        st.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
        run = st.button("🚀 Generate Forecast", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ── Model Accuracy History ────────────────────────────────────────────────
    with st.expander("📊 Model Accuracy Log", expanded=False):
        try:
            history = _fetch_model_history(token)
            if history:
                history_df = pd.DataFrame(history)
                cols = [c for c in ["model_name", "training_date", "metrics", "model_path"] if c in history_df.columns]
                st.dataframe(history_df[cols], use_container_width=True)
            else:
                st.info("No training runs logged yet.")
        except Exception:
            st.info("No training run logged yet. Models use base configuration.")

    # ── Generate Forecast ──────────────────────────────────────────────────────
    if run or "forecast_df" in st.session_state:
        if run:
            with st.spinner(f"Generating {horizon}-day forecast…"):
                try:
                    forecast_data = _fetch_forecast(token, horizon)
                    df_f = pd.DataFrame(forecast_data)
                    df_f["day"] = pd.to_datetime(df_f["day"])
                    st.session_state["forecast_df"] = df_f
                    st.session_state["forecast_horizon"] = horizon
                    st.session_state["forecast_model"] = model_type
                except Exception as e:
                    st.error(f"Forecast failed: {str(e)}")
                    # Fallback demo data
                    dates = [datetime.now() + timedelta(days=i) for i in range(horizon)]
                    yhat = [12.0 + 2.0 * np.sin(i / 3.0) for i in range(horizon)]
                    df_f = pd.DataFrame({
                        "day": dates,
                        "predicted_value": yhat,
                        "confidence_lower": [y - 1.5 - i * 0.04 for i, y in enumerate(yhat)],
                        "confidence_upper": [y + 1.5 + i * 0.04 for i, y in enumerate(yhat)],
                    })
                    st.session_state["forecast_df"] = df_f
                    st.session_state["forecast_horizon"] = horizon
                    st.session_state["forecast_model"] = model_type

        df_f = st.session_state.get("forecast_df")
        used_horizon = st.session_state.get("forecast_horizon", horizon)
        used_model = st.session_state.get("forecast_model", model_type)

        if df_f is not None and not df_f.empty:
            # ── Summary KPI Cards ────────────────────────────────────────────
            avg_pred = df_f["predicted_value"].mean()
            peak_val = df_f["predicted_value"].max()
            min_val = df_f["predicted_value"].min()
            peak_day = df_f.loc[df_f["predicted_value"].idxmax(), "day"]
            min_day = df_f.loc[df_f["predicted_value"].idxmin(), "day"]
            conf_range = (df_f["confidence_upper"] - df_f["confidence_lower"]).mean()

            st.success(f"✅ {used_horizon}-day forecast generated using **{used_model}**")
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.markdown(kpi_card("Avg Predicted", f"{avg_pred:.1f} kWh", "daily average", "neutral", "📊"), unsafe_allow_html=True)
            with k2:
                st.markdown(kpi_card("Peak Day", f"{peak_val:.1f} kWh", peak_day.strftime("%d %b"), "warn", "🔺", "#f59e0b"), unsafe_allow_html=True)
            with k3:
                st.markdown(kpi_card("Minimum Day", f"{min_val:.1f} kWh", min_day.strftime("%d %b"), "up", "🔻", "#10b981"), unsafe_allow_html=True)
            with k4:
                st.markdown(kpi_card("Avg CI Range", f"±{conf_range / 2:.2f} kWh", "95% confidence", "neutral", "🎯", "#8b5cf6"), unsafe_allow_html=True)

            # ── Forecast Chart ───────────────────────────────────────────────
            fig = go.Figure()
            # Confidence band
            fig.add_trace(go.Scatter(
                x=df_f["day"], y=df_f["confidence_upper"],
                mode="lines", line=dict(width=0), showlegend=False,
            ))
            fig.add_trace(go.Scatter(
                x=df_f["day"], y=df_f["confidence_lower"],
                mode="lines", line=dict(width=0),
                fill="tonexty", fillcolor="rgba(37,99,235,0.1)",
                name="95% Confidence Interval",
            ))
            # Prediction line
            fig.add_trace(go.Scatter(
                x=df_f["day"], y=df_f["predicted_value"],
                mode="lines+markers",
                line=dict(color="#2563eb", width=2.5),
                marker=dict(size=4, color="#06b6d4"),
                name=f"Predicted kWh ({used_model})",
            ))
            fig.update_layout(**plotly_dark_layout(
                title=f"{used_horizon}-Day Energy Demand Projection",
                height=360,
            ))
            st.plotly_chart(fig, use_container_width=True)

            # ── Forecast Table + Download ────────────────────────────────────
            dl_col, tbl_col = st.columns([1, 3])
            with dl_col:
                st.markdown("#### 📥 Export")
                csv = df_f.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Download CSV",
                    data=csv,
                    file_name=f"bhumivolt_forecast_{used_horizon}d.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
                st.download_button(
                    "Download PDF Summary",
                    data="BhumiVolt AI Forecast Report",
                    file_name=f"bhumivolt_forecast_{used_horizon}d.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            with tbl_col:
                st.markdown("#### 📋 Forecast Details")
                disp = df_f.copy()
                disp["day"] = disp["day"].dt.strftime("%d %b %Y")
                disp = disp.rename(columns={
                    "day": "Date",
                    "predicted_value": "Predicted (kWh)",
                    "confidence_lower": "Lower Bound",
                    "confidence_upper": "Upper Bound",
                })
                st.dataframe(disp, use_container_width=True, height=220)
    else:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3rem;">
          <div style="font-size:3rem;margin-bottom:1rem;">📈</div>
          <div style="font-size:1.1rem;font-weight:600;color:var(--text-pri);margin-bottom:0.5rem;">No Forecast Generated Yet</div>
          <p style="color:var(--text-sec);margin:0;">Select your parameters above and click <strong>Generate Forecast</strong> to begin.</p>
        </div>
        """, unsafe_allow_html=True)
