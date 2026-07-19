"""BhumiVolt AI — Frontend Application Entrypoint"""
import streamlit as st

# Page config MUST be first
st.set_page_config(
    page_title="BhumiVolt AI – Intelligent Energy Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject design system CSS
from frontend.styles.theme import inject_css
inject_css()

# Core imports
from frontend.utils.api import APIClient
from frontend.pages.dashboard import show_dashboard_page
from frontend.pages.energy_analytics import show_energy_analytics_page
from frontend.pages.forecast import show_forecast_page
from frontend.pages.weather import show_weather_page
from frontend.pages.holiday import show_holiday_page
from frontend.pages.recommendations import show_recommendations_page
from frontend.pages.carbon import show_carbon_page
from frontend.pages.reports import show_reports_page
from frontend.pages.settings import show_settings_page
from frontend.pages.my_bill import show_my_bill_page
from frontend.pages.ai_advisor import show_ai_advisor_page

# ─── Session State Init ──────────────────────────────────────────────────────
if "jwt_token" not in st.session_state:
    st.session_state.jwt_token = None
if "active_page" not in st.session_state:
    st.session_state.active_page = "🏠 Dashboard"
if "theme" not in st.session_state:
    st.session_state.theme = "Dark Mode (Recommended)"

# ─── Navigation items ────────────────────────────────────────────────────────
NAV_ITEMS = [
    "🏠 Dashboard",
    "📊 Energy Analytics",
    "📈 Forecast",
    "🌦 Weather",
    "📅 Holiday Analysis",
    "⚡ Carbon Footprint",
    "💡 AI Recommendations",
    "🏠 My Electricity Bill",
    "🤖 AI Energy Advisor",
    "📄 Reports",
    "⚙ Settings",
]

# ─── Login / Registration ─────────────────────────────────────────────────────
if st.session_state.jwt_token is None:
    st.markdown("""
    <div class="login-wrapper">
      <div class="login-logo-ring">⚡</div>
      <div class="login-hero-title">BhumiVolt AI</div>
      <p class="login-hero-sub">Intelligent Energy Analytics &amp; Smart Bill Prediction Platform</p>
    </div>
    """, unsafe_allow_html=True)

    col_space1, col_login, col_divider, col_reg, col_space2 = st.columns([1, 3, 0.2, 3, 1])

    with col_login:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("#### 🔑 Sign In")
        login_email = st.text_input("Email Address", value="admin@energyplatform.com", key="login_email")
        login_password = st.text_input("Password", type="password", value="admin123", key="login_pass")
        if st.button("Sign In →", use_container_width=True):
            with st.spinner("Authenticating…"):
                try:
                    token = APIClient.login(email=login_email, password=login_password)
                    st.session_state.jwt_token = token
                    st.success("Access granted!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Authentication failed: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col_divider:
        st.markdown("<div style='height:200px;border-left:1px solid rgba(255,255,255,0.06);margin:auto;'></div>",
                    unsafe_allow_html=True)

    with col_reg:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("#### 👤 Create Account")
        reg_name = st.text_input("Full Name", value="Energy Analyst", key="reg_name")
        reg_email = st.text_input("Email Address", key="reg_email")
        reg_password = st.text_input("Password", type="password", key="reg_pass")
        reg_role = st.selectbox("Role", ["customer", "analyst", "administrator"], index=1)
        if st.button("Create Account →", use_container_width=True, key="btn_reg"):
            with st.spinner("Creating profile…"):
                try:
                    APIClient.register(email=reg_email, password=reg_password, full_name=reg_name, role=reg_role)
                    st.success("Registered successfully! Sign in with your credentials.")
                except Exception as e:
                    st.error(f"Registration failed: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

# ─── Authenticated App ────────────────────────────────────────────────────────
else:
    # Fetch user profile
    try:
        current_user = APIClient.get_profile()
        user_name = current_user.get("full_name", "User")
        user_role = current_user.get("role", "analyst").upper()
        user_initial = user_name[0].upper() if user_name else "U"
    except Exception:
        user_name = "Analyst"
        user_role = "ANALYST"
        user_initial = "A"

    # ── Sidebar ─────────────────────────────────────────────────────────────
    with st.sidebar:
        # Logo
        st.markdown("""
        <div class="sb-logo">
          <div class="sb-logo-icon">⚡</div>
          <div>
            <div class="sb-logo-text">BhumiVolt AI</div>
            <div class="sb-logo-sub">Energy Intelligence Platform</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Navigation
        page = st.radio(
            "Navigation",
            NAV_ITEMS,
            index=NAV_ITEMS.index(st.session_state.active_page)
            if st.session_state.active_page in NAV_ITEMS else 0,
            label_visibility="collapsed"
        )
        st.session_state.active_page = page

        # Spacer
        st.markdown("<div style='flex:1;min-height:2rem'></div>", unsafe_allow_html=True)

        # User info + logout
        st.markdown(f"""
        <div class="sb-user">
          <div class="sb-avatar">{user_initial}</div>
          <div>
            <div class="sb-user-name">{user_name}</div>
            <div class="sb-user-role">{user_role}</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.jwt_token = None
            st.session_state.chat_loaded = False
            st.session_state.active_page = "🏠 Dashboard"
            st.rerun()

    # ── Page Routing ─────────────────────────────────────────────────────────
    try:
        if page == "🏠 Dashboard":
            show_dashboard_page()
        elif page == "📊 Energy Analytics":
            show_energy_analytics_page()
        elif page == "📈 Forecast":
            show_forecast_page()
        elif page == "🌦 Weather":
            show_weather_page()
        elif page == "📅 Holiday Analysis":
            show_holiday_page()
        elif page == "⚡ Carbon Footprint":
            show_carbon_page()
        elif page == "💡 AI Recommendations":
            show_recommendations_page()
        elif page == "🏠 My Electricity Bill":
            show_my_bill_page()
        elif page == "🤖 AI Energy Advisor":
            show_ai_advisor_page()
        elif page == "📄 Reports":
            show_reports_page()
        elif page == "⚙ Settings":
            show_settings_page()
    except Exception as e:
        import traceback
        st.markdown('<div class="card error-card">', unsafe_allow_html=True)
        st.error(f"⚠️ Page rendering error: **{str(e)}**")
        with st.expander("Show technical details"):
            st.code(traceback.format_exc())
        st.markdown('</div>', unsafe_allow_html=True)
