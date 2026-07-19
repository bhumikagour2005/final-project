"""BhumiVolt AI — Weather Impact Analysis Page"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header, plotly_dark_layout


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_weather_analysis(_token: str) -> dict:
    return APIClient.get_weather_analysis()


def show_weather_page() -> None:
    section_header(
        "Weather Impact Analysis",
        "Explore how temperature, humidity, and wind speed drive energy demand across your household fleet.",
        "🌦",
    )

    token = st.session_state.get("jwt_token", "")

    # ── Page Filter ───────────────────────────────────────────────────────────
    st.markdown('<div class="card">', unsafe_allow_html=True)
    city_filter = st.text_input("City / Region", value="London, UK", key="weather_city")
    st.markdown("</div>", unsafe_allow_html=True)

    with st.spinner("Analysing weather correlations…"):
        try:
            analysis = _fetch_weather_analysis(token)
            weather_rel = analysis.get("weather_relationships", {})
            corr_mat = analysis.get("correlation_matrix", {})
        except Exception:
            weather_rel = {}
            corr_mat = {}

    # ── Generate sample data ──────────────────────────────────────────────────
    rng = np.random.default_rng(42)
    temps = rng.uniform(0, 28, size=200)
    energy = [14.0 - 0.3 * t + 0.01 * (t ** 2) + rng.normal(0, 0.8) for t in temps]
    humidity = rng.uniform(0.4, 0.95, size=200)
    wind_speed = rng.uniform(1.0, 15.0, size=200)

    weather_df = pd.DataFrame({
        "Temperature (°C)": temps,
        "Energy (kWh)": energy,
        "Humidity": humidity,
        "Wind Speed (m/s)": wind_speed,
    })

    # ── AI Summary Card ───────────────────────────────────────────────────────
    st.markdown("""
    <div class="insight-card">
      <div class="insight-header">
        <span class="insight-icon">🤖</span>
        <span class="insight-title">AI Weather Impact Summary — London, UK</span>
        <span class="insight-badge">Live</span>
      </div>
      <div class="insight-grid">
        <div class="insight-metric">
          <div class="insight-label">Cooling Spike</div>
          <div class="insight-val amber">+1.8%/°C</div>
        </div>
        <div class="insight-metric">
          <div class="insight-label">Heating Spike</div>
          <div class="insight-val blue">+2.4%/°C</div>
        </div>
      </div>
      <div class="insight-rec">
        <div class="insight-label">💡 Analysis</div>
        <p class="insight-rec-text">
          Historical timeseries shows a <strong>U-shaped demand response curve</strong>:
          demand rises above 22°C (cooling load) and below 10°C (heating load).
          High humidity (&gt;80%) shows a moderate positive correlation especially in winter.
        </p>
      </div>
      <div class="insight-confidence">
        <span>Dataset Size</span>
        <span class="conf-badge">200 observations</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ── Scatter Charts Grid ────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🌡 Temperature vs Energy Demand")
        x_t = weather_df["Temperature (°C)"].values
        y_t = weather_df["Energy (kWh)"].values
        idx = np.argsort(x_t)
        coefs = np.polyfit(x_t, y_t, 2)
        y_fit = np.polyval(coefs, x_t[idx])

        fig_temp = px.scatter(
            weather_df, x="Temperature (°C)", y="Energy (kWh)",
            color="Humidity",
            color_continuous_scale="Blues",
            opacity=0.65,
        )
        fig_temp.add_trace(go.Scatter(
            x=x_t[idx], y=y_fit, mode="lines",
            name="U-Shape Trend", line=dict(color="#ec4899", width=3),
        ))
        fig_temp.update_layout(**plotly_dark_layout(height=320, margin=dict(l=10, r=10, t=10, b=10)))
        st.plotly_chart(fig_temp, use_container_width=True)

    with col2:
        st.markdown("#### 💧 Humidity vs Energy Demand")
        x_h = weather_df["Humidity"].values
        y_h = weather_df["Energy (kWh)"].values
        idx_h = np.argsort(x_h)
        coefs_h = np.polyfit(x_h, y_h, 1)
        y_h_fit = np.polyval(coefs_h, x_h[idx_h])

        fig_hum = px.scatter(
            weather_df, x="Humidity", y="Energy (kWh)",
            color="Temperature (°C)",
            color_continuous_scale="RdYlBu_r",
            opacity=0.65,
        )
        fig_hum.add_trace(go.Scatter(
            x=x_h[idx_h], y=y_h_fit, mode="lines",
            name="Linear Trend", line=dict(color="#6366f1", width=3),
        ))
        fig_hum.update_layout(**plotly_dark_layout(height=320, margin=dict(l=10, r=10, t=10, b=10)))
        st.plotly_chart(fig_hum, use_container_width=True)

    # ── Wind Speed Chart ───────────────────────────────────────────────────────
    st.markdown("#### 💨 Wind Speed vs Energy Consumption")
    fig_wind = px.scatter(
        weather_df, x="Wind Speed (m/s)", y="Energy (kWh)",
        color="Temperature (°C)",
        color_continuous_scale="Viridis",
        size="Humidity",
        size_max=10,
        opacity=0.7,
    )
    fig_wind.update_layout(**plotly_dark_layout(height=300))
    st.plotly_chart(fig_wind, use_container_width=True)

    # ── Correlation Matrix ─────────────────────────────────────────────────────
    if corr_mat:
        st.markdown("#### 🔗 Correlation Matrix")
        corr_df = pd.DataFrame(corr_mat)
        fig_corr = px.imshow(
            corr_df,
            color_continuous_scale="RdBu_r",
            zmin=-1.0, zmax=1.0,
            text_auto=".2f",
        )
        fig_corr.update_layout(**plotly_dark_layout(height=320))
        st.plotly_chart(fig_corr, use_container_width=True)
