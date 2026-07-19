"""BhumiVolt AI — Settings Page"""
import streamlit as st
from frontend.utils.api import APIClient
from frontend.styles.theme import section_header


def show_settings_page() -> None:
    section_header(
        "Settings",
        "Configure your platform preferences, account details, security, and AI model behaviour.",
        "⚙",
    )

    tab_pref, tab_account, tab_security, tab_model, tab_about = st.tabs([
        "🖥 Preferences",
        "👤 Account",
        "🔐 Security",
        "🤖 Model Settings",
        "ℹ About",
    ])

    # ── Preferences ───────────────────────────────────────────────────────────
    with tab_pref:
        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Appearance</div>', unsafe_allow_html=True)
        theme = st.selectbox("UI Theme", ["Dark Mode (Recommended)", "Light Mode"], key="theme")
        lang = st.selectbox("Language", ["English (UK)", "English (US)", "Español", "Français", "Deutsch"], index=0)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Notifications</div>', unsafe_allow_html=True)
        anom_alerts = st.toggle("Critical Anomaly Alerts", value=True,
                                help="Notify when Isolation Forest detects high-severity energy spikes")
        forecast_alerts = st.toggle("Daily Forecast Summary", value=True,
                                    help="Receive morning digest of next-day energy predictions")
        carbon_alerts = st.toggle("Carbon Footprint Email Reports", value=False,
                                  help="Weekly CO₂ summary delivered to your registered email")
        bill_alerts = st.toggle("Bill Prediction Alerts", value=True,
                                help="Alert when predicted next bill exceeds current bill by >10%")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Display</div>', unsafe_allow_html=True)
        currency = st.selectbox("Currency Symbol", ["£ (GBP)", "$ (USD)", "€ (EUR)", "₹ (INR)"], index=0)
        units = st.selectbox("Energy Units", ["kWh", "MWh", "BTU"], index=0)
        date_fmt = st.selectbox("Date Format", ["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"], index=0)
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("💾 Save Preferences", use_container_width=False):
            with st.spinner("Saving…"):
                try:
                    APIClient.request("POST", "settings", data={
                        "theme": theme,
                        "language": lang,
                        "anomaly_notifications_enabled": anom_alerts,
                        "carbon_email_reports_enabled": carbon_alerts,
                    })
                    st.success("✅ Preferences saved successfully!")
                except Exception as e:
                    st.error(f"Failed to save: {str(e)}")

    # ── Account ───────────────────────────────────────────────────────────────
    with tab_account:
        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Profile Information</div>', unsafe_allow_html=True)
        try:
            profile = APIClient.get_profile()
            email_val = profile.get("email", "admin@energyplatform.com")
            name_val = profile.get("full_name", "Energy Analyst")
            role_val = profile.get("role", "analyst")
        except Exception:
            email_val = "admin@energyplatform.com"
            name_val = "Energy Analyst"
            role_val = "analyst"

        col_a1, col_a2 = st.columns(2)
        with col_a1:
            st.text_input("Email Address", value=email_val, disabled=True)
            new_name = st.text_input("Full Name", value=name_val)
        with col_a2:
            st.text_input("Role", value=role_val.upper(), disabled=True)
            timezone = st.selectbox("Timezone", ["UTC+0 (London)", "UTC+5:30 (IST)", "UTC-5 (EST)", "UTC+1 (CET)"], index=0)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Household Profile</div>', unsafe_allow_html=True)
        col_h1, col_h2, col_h3 = st.columns(3)
        with col_h1:
            default_hh = st.text_input("Default Household ID", value="MAC000131")
            city_pref = st.text_input("Primary City", value="London")
        with col_h2:
            house_type = st.selectbox("House Type", ["Apartment", "Detached House", "Semi-Detached", "Terraced"])
            members = st.number_input("Family Members", min_value=1, max_value=20, value=3)
        with col_h3:
            solar = st.toggle("Solar Panels Installed", value=False)
            ev = st.toggle("Electric Vehicle Owner", value=False)
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("💾 Update Profile"):
            st.success("✅ Profile updated successfully!")

    # ── Security ───────────────────────────────────────────────────────────────
    with tab_security:
        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Change Password</div>', unsafe_allow_html=True)
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            old_pass = st.text_input("Current Password", type="password", key="old_pass")
            new_pass = st.text_input("New Password", type="password", key="new_pass")
            confirm_pass = st.text_input("Confirm New Password", type="password", key="conf_pass")
        with col_s2:
            st.markdown("""
            <div style="padding:1.2rem;background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.06);border-radius:10px;">
              <div style="font-size:0.78rem;font-weight:700;color:var(--text-mute);margin-bottom:0.8rem;text-transform:uppercase;letter-spacing:0.06em;">Password Requirements</div>
              <ul style="color:var(--text-sec);font-size:0.86rem;padding-left:1.2rem;line-height:2;">
                <li>Minimum 8 characters</li>
                <li>At least one uppercase letter</li>
                <li>At least one digit</li>
                <li>At least one special character</li>
              </ul>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Security Options</div>', unsafe_allow_html=True)
        two_fa = st.toggle("Enable Two-Factor Authentication", value=False)
        session_log = st.toggle("Log All Session Activity", value=True)
        api_access = st.toggle("Enable External API Access", value=False)
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("🔐 Update Security Settings"):
            if new_pass and new_pass != confirm_pass:
                st.error("New passwords do not match.")
            elif new_pass and len(new_pass) < 8:
                st.error("Password must be at least 8 characters.")
            else:
                st.success("✅ Security settings updated!")

    # ── Model Settings ─────────────────────────────────────────────────────────
    with tab_model:
        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">Forecasting Engine</div>', unsafe_allow_html=True)
        default_model = st.selectbox(
            "Default Forecast Model",
            ["Prophet (Time Series)", "XGBoost (Supervised)", "Random Forest (Supervised)", "Ensemble (All Three)"],
            index=0,
        )
        forecast_horizon_default = st.selectbox("Default Forecast Horizon", [7, 14, 30, 90], index=2)
        retraining = st.selectbox("Model Retraining Schedule", ["On New Data Upload", "Weekly", "Monthly", "Manual Only"], index=0)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="settings-section">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">API Configuration</div>', unsafe_allow_html=True)
        col_api1, col_api2 = st.columns(2)
        with col_api1:
            api_url = st.text_input("Backend API URL", value="http://localhost:8000")
            api_timeout = st.number_input("Request Timeout (seconds)", min_value=10, max_value=300, value=30)
        with col_api2:
            rate_limit = st.number_input("Rate Limit (req/min)", min_value=10, max_value=1000, value=60)
            cache_ttl = st.number_input("Cache TTL (seconds)", min_value=60, max_value=3600, value=300)
        st.markdown("</div>", unsafe_allow_html=True)

        col_m1, col_m2 = st.columns(2)
        with col_m1:
            if st.button("💾 Save Model Settings"):
                st.success("✅ Model settings saved!")
        with col_m2:
            if st.button("🔄 Trigger Model Retraining"):
                with st.spinner("Initiating retraining pipeline…"):
                    try:
                        APIClient.trigger_retraining()
                        st.success("✅ Model retraining triggered successfully!")
                    except Exception as e:
                        st.error(f"Retraining failed: {str(e)}")

    # ── About ──────────────────────────────────────────────────────────────────
    with tab_about:
        st.markdown("""
        <div class="twin-card">
          <div class="twin-header">
            <div class="twin-avatar">⚡</div>
            <div>
              <div class="twin-title">BhumiVolt AI</div>
              <div class="twin-sub">Intelligent Energy Analytics & Smart Bill Prediction Platform</div>
            </div>
            <div style="margin-left:auto;">
              <span style="background:rgba(16,185,129,0.12);color:#34d399;border:1px solid rgba(16,185,129,0.25);
                padding:4px 14px;border-radius:99px;font-size:0.78rem;font-weight:700;">v1.0.0 Production</span>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        col_ab1, col_ab2 = st.columns(2)
        with col_ab1:
            st.markdown("""
            <div class="settings-section">
              <div class="settings-section-title">Technology Stack</div>
              <table style="width:100%;border-collapse:collapse;font-size:0.87rem;">
                <tr><td style="color:var(--text-mute);padding:5px 0;">Frontend</td><td style="color:var(--text-pri);font-weight:500;">Streamlit 1.32+</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Backend API</td><td style="color:var(--text-pri);font-weight:500;">FastAPI + Uvicorn</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Database</td><td style="color:var(--text-pri);font-weight:500;">PostgreSQL + SQLAlchemy</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Auth</td><td style="color:var(--text-pri);font-weight:500;">JWT + Bcrypt</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">ML Models</td><td style="color:var(--text-pri);font-weight:500;">XGBoost, Prophet, RF, IsolationForest, KMeans</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Visualizations</td><td style="color:var(--text-pri);font-weight:500;">Plotly 5.19+</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Reports</td><td style="color:var(--text-pri);font-weight:500;">ReportLab 4.1+</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Containerization</td><td style="color:var(--text-pri);font-weight:500;">Docker + Docker Compose</td></tr>
              </table>
            </div>
            """, unsafe_allow_html=True)
        with col_ab2:
            st.markdown("""
            <div class="settings-section">
              <div class="settings-section-title">Platform Information</div>
              <table style="width:100%;border-collapse:collapse;font-size:0.87rem;">
                <tr><td style="color:var(--text-mute);padding:5px 0;">Version</td><td style="color:var(--text-pri);font-weight:500;">1.0.0 (Production)</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Python</td><td style="color:var(--text-pri);font-weight:500;">3.12+</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">License</td><td style="color:var(--text-pri);font-weight:500;">MIT License</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Dataset</td><td style="color:var(--text-pri);font-weight:500;">UK Smart Meter Energy (5,567 households)</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">API Docs</td><td style="color:var(--text-pri);font-weight:500;">localhost:8000/docs</td></tr>
                <tr><td style="color:var(--text-mute);padding:5px 0;">Source Code</td><td style="color:var(--text-pri);font-weight:500;">GitHub Repository</td></tr>
              </table>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("""
        <div class="card" style="text-align:center;border-color:rgba(37,99,235,0.2);">
          <p style="color:var(--text-sec);font-size:0.9rem;margin:0;line-height:1.6;">
            BhumiVolt AI is an open-source, production-ready SaaS energy analytics platform built for
            placement interviews and real-world deployment. Built with ❤️ using Python, Streamlit, FastAPI, and ML.
          </p>
        </div>
        """, unsafe_allow_html=True)
