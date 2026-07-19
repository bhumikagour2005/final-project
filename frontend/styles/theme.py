"""
BhumiVolt AI — Central Design System
Provides CSS injection, reusable card renderers, and shared Plotly layout helpers.
"""
import streamlit as st


# ─── Shared Plotly layout ────────────────────────────────────────────────────

def plotly_dark_layout(**overrides) -> dict:
    """Return a base Plotly layout dict optimized dynamically for the current theme."""
    theme = st.session_state.get("theme", "Dark Mode")
    is_light = "Light" in theme
    
    font_color = "#475569" if is_light else "#94a3b8"
    grid_color = "rgba(0,0,0,0.04)" if is_light else "rgba(255,255,255,0.04)"
    line_color = "rgba(0,0,0,0.06)" if is_light else "rgba(255,255,255,0.06)"
    hover_bg = "#ffffff" if is_light else "#0d1525"
    hover_font = "#0f172a" if is_light else "#f1f5f9"
    
    base = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=font_color, size=12),
        title_font=dict(family="Inter, sans-serif", color="#0f172a" if is_light else "#f1f5f9", size=16),
        xaxis=dict(
            showgrid=True,
            gridcolor=grid_color,
            zeroline=False,
            tickfont=dict(color="#64748b"),
            linecolor=line_color,
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=grid_color,
            zeroline=False,
            tickfont=dict(color="#64748b"),
            linecolor=line_color,
        ),
        legend=dict(
            bgcolor="rgba(255,255,255,0.9)" if is_light else "rgba(13,21,37,0.6)",
            bordercolor="rgba(0,0,0,0.08)" if is_light else "rgba(255,255,255,0.08)",
            borderwidth=1,
            font=dict(color="#475569" if is_light else "#94a3b8"),
        ),
        margin=dict(l=16, r=16, t=48, b=16),
        hoverlabel=dict(
            bgcolor=hover_bg,
            bordercolor="rgba(37,99,235,0.6)",
            font=dict(color=hover_font),
        ),
    )
    base.update(overrides)
    return base


# ─── KPI Card renderer ───────────────────────────────────────────────────────

def kpi_card(title: str, value: str, delta: str = "", delta_type: str = "neutral",
             icon: str = "", accent: str = "#2563eb") -> str:
    """
    Returns HTML for a premium KPI metric card.
    delta_type: 'up' (green), 'down' (red), 'neutral' (blue), 'warn' (amber)
    """
    delta_colors = {
        "up":      "#10b981",
        "down":    "#ef4444",
        "neutral": "#2563eb",
        "warn":    "#f59e0b",
    }
    dc = delta_colors.get(delta_type, "#64748b")

    delta_html = ""
    if delta:
        delta_html = f'<div class="kpi-delta" style="color:{dc};">{delta}</div>'

    icon_html = f'<div class="kpi-icon" style="color:{accent};">{icon}</div>' if icon else ""

    return f"""
    <div class="kpi-card">
      {icon_html}
      <div class="kpi-label">{title}</div>
      <div class="kpi-value">{value}</div>
      {delta_html}
    </div>
    """


# ─── Section hero header ─────────────────────────────────────────────────────

def section_header(title: str, subtitle: str = "", icon: str = "") -> None:
    """Render a consistent page section header with icon, title and subtitle."""
    icon_html = f'<span style="font-size:2rem;margin-right:0.6rem;">{icon}</span>' if icon else ""
    sub_html = f'<p class="page-subtitle">{subtitle}</p>' if subtitle else ""
    st.markdown(f"""
    <div class="page-header">
      <h1 class="page-title">{icon_html}{title}</h1>
      {sub_html}
    </div>
    """, unsafe_allow_html=True)


# ─── Badge renderer ──────────────────────────────────────────────────────────

def badge(text: str, color: str = "#2563eb") -> str:
    """Return an inline HTML badge/chip."""
    return (
        f'<span style="background:rgba({_hex_to_rgba(color)},0.15);color:{color};'
        f'border:1px solid rgba({_hex_to_rgba(color)},0.35);'
        f'padding:3px 10px;border-radius:20px;font-size:0.75rem;font-weight:600;">'
        f'{text}</span>'
    )


def _hex_to_rgba(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"{r},{g},{b}"


# ─── Insight card ────────────────────────────────────────────────────────────

def insight_card(
    monthly_saving: str,
    peak_hours: str,
    recommendation: str,
    confidence: str,
) -> str:
    """Return HTML for the AI insights panel card."""
    return f"""
    <div class="insight-card">
      <div class="insight-header">
        <span class="insight-icon">🤖</span>
        <span class="insight-title">AI Insights</span>
        <span class="insight-badge">Live</span>
      </div>
      <div class="insight-grid">
        <div class="insight-metric">
          <div class="insight-label">Est. Monthly Saving</div>
          <div class="insight-val green">{monthly_saving}</div>
        </div>
        <div class="insight-metric">
          <div class="insight-label">Peak Usage Hours</div>
          <div class="insight-val blue">{peak_hours}</div>
        </div>
      </div>
      <div class="insight-rec">
        <div class="insight-label">💡 Recommendation</div>
        <p class="insight-rec-text">{recommendation}</p>
      </div>
      <div class="insight-confidence">
        <span>Confidence</span>
        <span class="conf-badge">{confidence}</span>
      </div>
    </div>
    """


# ─── Full CSS injection ───────────────────────────────────────────────────────

def inject_css() -> None:
    theme = st.session_state.get("theme", "Dark Mode")
    is_light = "Light" in theme

    if is_light:
        theme_tokens = """
        :root {
          --bg-base:    #f8fafc;
          --bg-surface: #ffffff;
          --bg-card:    rgba(255,255,255,0.95);
          --border:     rgba(0,0,0,0.06);
          --border-act: rgba(37,99,235,0.45);
          --blue:       #2563eb;
          --blue-lt:    #3b82f6;
          --cyan:       #0284c7;
          --green:      #10b981;
          --amber:      #d97706;
          --red:        #dc2626;
          --pink:       #db2777;
          --violet:     #7c3aed;
          --text-pri:   #0f172a;
          --text-sec:   #475569;
          --text-mute:  #94a3b8;
          --radius:     12px;
          --radius-sm:  6px;
          --radius-lg:  18px;
          --shadow-sm:  0 1px 3px rgba(0,0,0,0.05);
          --shadow-md:  0 4px 16px rgba(0,0,0,0.08);
          --shadow-glow: 0 0 20px rgba(37,99,235,0.04);
        }
        .stApp {
          background: linear-gradient(160deg, #f8fafc 0%, #f1f5f9 60%, #e2e8f0 100%) !important;
          color: var(--text-pri) !important;
        }
        [data-testid="stSidebar"] {
          background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%) !important;
          border-right: 1px solid rgba(0,0,0,0.06) !important;
        }
        .sb-logo {
          border-bottom: 1px solid rgba(0,0,0,0.06);
        }
        .sb-user {
          border-top: 1px solid rgba(0,0,0,0.06);
        }
        [data-testid="stSidebar"] .stRadio label[data-checked="true"],
        [data-testid="stSidebar"] .stRadio input:checked + label {
          background: linear-gradient(90deg, rgba(37,99,235,0.08) 0%, rgba(37,99,235,0.02) 100%) !important;
          border-color: rgba(37,99,235,0.2) !important;
          color: var(--blue) !important;
        }
        [data-testid="stSidebar"] .stRadio label:hover {
          background: rgba(37,99,235,0.04) !important;
        }
        [data-testid="stForm"] {
          background: rgba(255,255,255,0.8) !important;
        }
        .stTabs [data-baseweb="tab-list"] {
          background: #f1f5f9 !important;
        }
        .stTabs [aria-selected="true"] {
          background: #ffffff !important;
          color: var(--blue) !important;
          box-shadow: var(--shadow-sm) !important;
        }
        .suggest-chips {
          background: rgba(0,0,0,0.02) !important;
        }
        """
    else:
        theme_tokens = """
        :root {
          --bg-base:    #080d1a;
          --bg-surface: #0d1525;
          --bg-card:    rgba(13,21,37,0.85);
          --border:     rgba(255,255,255,0.07);
          --border-act: rgba(37,99,235,0.5);
          --blue:       #2563eb;
          --blue-lt:    #3b82f6;
          --cyan:       #06b6d4;
          --green:      #10b981;
          --amber:      #f59e0b;
          --red:        #ef4444;
          --pink:       #ec4899;
          --violet:     #8b5cf6;
          --text-pri:   #f1f5f9;
          --text-sec:   #94a3b8;
          --text-mute:  #475569;
          --radius:     14px;
          --radius-sm:  8px;
          --radius-lg:  20px;
          --shadow-sm:  0 2px 8px rgba(0,0,0,0.3);
          --shadow-md:  0 8px 24px rgba(0,0,0,0.4);
          --shadow-glow: 0 0 30px rgba(37,99,235,0.15);
        }
        .stApp {
          background: linear-gradient(160deg, #080d1a 0%, #0a1120 60%, #060a14 100%) !important;
          color: var(--text-pri) !important;
        }
        [data-testid="stSidebar"] {
          background: linear-gradient(180deg, #08101f 0%, #060c18 100%) !important;
          border-right: 1px solid rgba(37,99,235,0.12) !important;
        }
        .sb-logo {
          border-bottom: 1px solid rgba(37,99,235,0.12);
        }
        .sb-user {
          border-top: 1px solid rgba(37,99,235,0.1);
        }
        [data-testid="stSidebar"] .stRadio label[data-checked="true"],
        [data-testid="stSidebar"] .stRadio input:checked + label {
          background: linear-gradient(90deg, rgba(37,99,235,0.18) 0%, rgba(37,99,235,0.06) 100%) !important;
          border-color: rgba(37,99,235,0.35) !important;
          color: #93c5fd !important;
        }
        [data-testid="stSidebar"] .stRadio label:hover {
          background: rgba(37,99,235,0.09) !important;
        }
        [data-testid="stForm"] {
          background: rgba(13,21,37,0.5) !important;
        }
        .stTabs [aria-selected="true"] {
          background: var(--blue) !important;
          color: white !important;
        }
        .stTabs [data-baseweb="tab-list"] {
          background: var(--bg-surface) !important;
        }
        .suggest-chips {
          background: rgba(255,255,255,0.02) !important;
        }
        """

    st.markdown(f"""
    <style>
    /* ── Google Fonts ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* ── Theme Switcher Tokens ── */
    {theme_tokens}

    /* ── Base overrides ── */
    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif !important; }}

    /* Hide Streamlit branding */
    #MainMenu, footer, header {{ visibility: hidden !important; }}
    .stDeployButton {{ display: none !important; }}
    [data-testid="stStatusWidget"] {{ display: none !important; }}

    /* ── Scrollbar ── */
    ::-webkit-scrollbar {{ width: 4px; height: 4px; }}
    ::-webkit-scrollbar-track {{ background: var(--bg-base); }}
    ::-webkit-scrollbar-thumb {{ background: rgba(37,99,235,0.35); border-radius: 99px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: rgba(37,99,235,0.6); }}

    /* ────────────────────────────────────────────────
       SIDEBAR
    ──────────────────────────────────────────────── */
    [data-testid="stSidebar"] {{
      min-width: 255px !important;
      max-width: 255px !important;
    }}
    [data-testid="stSidebar"] > div:first-child {{
      padding: 0 !important;
    }}

    /* Sidebar logo block */
    .sb-logo {{
      display: flex;
      align-items: center;
      gap: 11px;
      padding: 26px 18px 20px;
      margin-bottom: 8px;
    }}
    .sb-logo-icon {{
      width: 38px; height: 38px; border-radius: 10px;
      background: linear-gradient(135deg, var(--blue) 0%, #1d4ed8 100%);
      display: flex; align-items: center; justify-content: center;
      font-size: 1.15rem;
      box-shadow: 0 4px 16px rgba(37,99,235,0.4), 0 0 0 1px rgba(37,99,235,0.2);
    }}
    .sb-logo-text {{ font-size: 1.05rem; font-weight: 700; color: var(--text-pri); }}
    .sb-logo-sub  {{ font-size: 0.62rem; color: var(--text-mute); margin-top: 2px; letter-spacing: 0.01em; }}

    /* Sidebar nav radio widget */
    [data-testid="stSidebar"] .stRadio > label {{ display: none !important; }}

    [data-testid="stSidebar"] .stRadio > div {{
      display: flex !important;
      flex-direction: column !important;
      gap: 1px !important;
      padding: 4px 10px !important;
    }}
    [data-testid="stSidebar"] .stRadio label {{
      display: flex !important;
      align-items: center !important;
      padding: 9px 14px !important;
      border-radius: var(--radius-sm) !important;
      font-size: 0.875rem !important;
      font-weight: 500 !important;
      color: var(--text-sec) !important;
      cursor: pointer !important;
      transition: all 0.18s ease !important;
      border: 1px solid transparent !important;
      white-space: nowrap !important;
    }}
    /* Hide radio bullets */
    [data-testid="stSidebar"] .stRadio input[type="radio"] {{ display: none !important; }}
    [data-testid="stSidebar"] .stRadio div[role="radio"] {{ display: none !important; }}

    /* Sidebar user block */
    .sb-user {{
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 14px 18px;
      margin-top: auto;
    }}
    .sb-avatar {{
      width: 34px; height: 34px; border-radius: 50%;
      background: linear-gradient(135deg, var(--blue) 0%, var(--cyan) 100%);
      display: flex; align-items: center; justify-content: center;
      font-size: 0.9rem; font-weight: 700; color: white;
      flex-shrink: 0;
    }}
    .sb-user-name  {{ font-size: 0.84rem; font-weight: 600; color: var(--text-pri); }}
    .sb-user-role  {{ font-size: 0.68rem; color: var(--blue-lt); font-weight: 500; margin-top: 1px; }}

    /* Sidebar logout button */
    [data-testid="stSidebar"] .stButton > button {{
      background: rgba(239,68,68,0.08) !important;
      border: 1px solid rgba(239,68,68,0.22) !important;
      color: #f87171 !important;
      border-radius: var(--radius-sm) !important;
      font-size: 0.82rem !important;
      font-weight: 500 !important;
      width: 100% !important;
      margin: 6px 0 !important;
      padding: 8px !important;
      transition: all 0.2s !important;
    }}
    [data-testid="stSidebar"] .stButton > button:hover {{
      background: rgba(239,68,68,0.18) !important;
      border-color: rgba(239,68,68,0.45) !important;
    }}

    /* ────────────────────────────────────────────────
       MAIN CONTENT
    ──────────────────────────────────────────────── */
    .main .block-container {{
      padding: 2rem 2.5rem 3rem !important;
      max-width: 1420px !important;
    }}

    /* ── Page header ── */
    .page-header {{
      margin-bottom: 2rem;
      padding-bottom: 1.4rem;
      border-bottom: 1px solid var(--border);
    }}
    .page-title {{
      font-size: 1.85rem !important;
      font-weight: 700 !important;
      color: var(--text-pri) !important;
      margin: 0 0 0.35rem !important;
      letter-spacing: -0.025em;
    }}
    .page-subtitle {{
      font-size: 0.9rem;
      color: var(--text-sec);
      margin: 0;
      line-height: 1.55;
    }}

    /* ── Dashboard Hero ── */
    .hero-section {{
      background: linear-gradient(135deg, rgba(37,99,235,0.1) 0%, rgba(6,182,212,0.06) 50%, rgba(139,92,246,0.06) 100%);
      border: 1px solid rgba(37,99,235,0.2);
      border-radius: var(--radius-lg);
      padding: 2.5rem 3rem;
      margin-bottom: 2rem;
      position: relative;
      overflow: hidden;
    }}
    .hero-section::before {{
      content: '';
      position: absolute; inset: 0;
      background: radial-gradient(ellipse at 80% 50%, rgba(37,99,235,0.08) 0%, transparent 60%);
      pointer-events: none;
    }}
    .hero-greeting {{
      font-size: 0.88rem; font-weight: 600; letter-spacing: 0.08em;
      text-transform: uppercase; color: #60a5fa; margin-bottom: 0.5rem;
    }}
    .hero-title {{
      font-size: 2.4rem; font-weight: 800; letter-spacing: -0.03em;
      background: linear-gradient(135deg, #f1f5f9 0%, #93c5fd 50%, #67e8f9 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
      margin-bottom: 0.5rem; line-height: 1.1;
    }}
    .hero-sub {{
      font-size: 1rem; color: var(--text-sec); max-width: 520px; line-height: 1.6;
    }}
    .hero-badges {{
      display: flex; gap: 8px; margin-top: 1.5rem; flex-wrap: wrap;
    }}
    .hero-badge {{
      display: inline-flex; align-items: center; gap: 5px;
      padding: 5px 12px; border-radius: 99px; font-size: 0.78rem; font-weight: 600;
    }}
    .hero-badge.green {{ background: rgba(16,185,129,0.12); color: #34d399; border: 1px solid rgba(16,185,129,0.25); }}
    .hero-badge.blue  {{ background: rgba(37,99,235,0.12); color: #60a5fa; border: 1px solid rgba(37,99,235,0.25); }}
    .hero-badge.amber {{ background: rgba(245,158,11,0.12); color: #fbbf24; border: 1px solid rgba(245,158,11,0.25); }}
    .hero-badge.violet {{ background: rgba(139,92,246,0.12); color: #a78bfa; border: 1px solid rgba(139,92,246,0.25); }}

    /* ── KPI cards ── */
    .kpi-card {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.35rem 1.5rem;
      backdrop-filter: blur(16px);
      transition: all 0.25s ease;
      position: relative;
      overflow: hidden;
      height: 100%;
    }}
    .kpi-card::before {{
      content: '';
      position: absolute; top: 0; left: 0; right: 0; height: 2px;
      background: linear-gradient(90deg, var(--blue) 0%, var(--cyan) 100%);
      opacity: 0;
      transition: opacity 0.25s;
    }}
    .kpi-card::after {{
      content: '';
      position: absolute; bottom: 0; right: 0;
      width: 80px; height: 80px;
      background: radial-gradient(circle, rgba(37,99,235,0.06) 0%, transparent 70%);
      pointer-events: none;
    }}
    .kpi-card:hover {{
      border-color: var(--border-act);
      transform: translateY(-3px);
      box-shadow: var(--shadow-md);
    }}
    .kpi-card:hover::before {{ opacity: 1; }}
    .kpi-icon  {{ font-size: 1.5rem; margin-bottom: 0.6rem; }}
    .kpi-label {{
      font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em;
      text-transform: uppercase; color: var(--text-mute); margin-bottom: 0.5rem;
    }}
    .kpi-value {{
      font-size: 1.8rem; font-weight: 700; color: var(--text-pri);
      line-height: 1; margin-bottom: 0.5rem; letter-spacing: -0.025em;
    }}
    .kpi-delta {{ font-size: 0.78rem; font-weight: 500; }}

    /* ── Generic content card ── */
    .card {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.5rem;
      backdrop-filter: blur(16px);
      margin-bottom: 1.25rem;
      transition: all 0.25s ease;
    }}
    .card:hover {{
      border-color: rgba(37,99,235,0.22);
      box-shadow: var(--shadow-md);
    }}
    .error-card {{ border-color: rgba(239,68,68,0.3) !important; }}

    /* ── Metric inside card ── */
    .metric-title {{ font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--text-mute); margin-bottom: 0.4rem; }}
    .metric-value {{ font-size: 1.65rem; font-weight: 700; color: var(--text-pri); line-height: 1; letter-spacing: -0.025em; }}
    .metric-delta {{ font-size: 0.78rem; font-weight: 500; margin-top: 0.4rem; }}
    .delta-up   {{ color: var(--green); }}
    .delta-down {{ color: var(--red); }}

    /* ── AI Insight card ── */
    .insight-card {{
      background: linear-gradient(135deg, rgba(37,99,235,0.09) 0%, rgba(6,182,212,0.05) 100%);
      border: 1px solid rgba(37,99,235,0.28);
      border-radius: var(--radius);
      padding: 1.5rem;
      position: relative;
      overflow: hidden;
    }}
    .insight-card::before {{
      content: '';
      position: absolute; inset: 0;
      background: radial-gradient(ellipse at top right, rgba(6,182,212,0.08) 0%, transparent 60%);
      pointer-events: none;
    }}
    .insight-header {{
      display: flex; align-items: center; gap: 10px; margin-bottom: 1.2rem;
    }}
    .insight-icon  {{ font-size: 1.3rem; }}
    .insight-title {{ font-size: 1rem; font-weight: 600; color: var(--text-pri); flex: 1; }}
    .insight-badge {{
      background: rgba(16,185,129,0.15); color: var(--green);
      border: 1px solid rgba(16,185,129,0.3);
      padding: 2px 9px; border-radius: 20px; font-size: 0.65rem; font-weight: 700;
      animation: pulse-badge 2.5s infinite;
    }}
    @keyframes pulse-badge {{ 0%,100%{{opacity:1;}} 50%{{opacity:.45;}} }}
    .insight-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 1rem; }}
    .insight-metric {{ background: rgba(0,0,0,0.02); border-radius: var(--radius-sm); padding: 12px; border: 1px solid var(--border); }}
    .insight-label {{ font-size: 0.67rem; font-weight: 700; color: var(--text-mute); text-transform: uppercase; letter-spacing: 0.07em; margin-bottom: 6px; }}
    .insight-val   {{ font-size: 1.2rem; font-weight: 700; }}
    .insight-val.green {{ color: var(--green); }}
    .insight-val.blue  {{ color: var(--cyan); }}
    .insight-val.amber {{ color: var(--amber); }}
    .insight-rec   {{ background: rgba(0,0,0,0.015); border-radius: var(--radius-sm); padding: 12px; margin-bottom: 1rem; border: 1px solid var(--border); }}
    .insight-rec-text  {{ font-size: 0.87rem; color: var(--text-sec); margin: 6px 0 0; line-height: 1.55; }}
    .insight-confidence {{ display: flex; align-items: center; justify-content: space-between; font-size: 0.78rem; color: var(--text-mute); }}
    .conf-badge {{ background: rgba(37,99,235,0.15); color: #60a5fa; border-radius: 20px; padding: 2px 10px; font-weight: 600; border: 1px solid rgba(37,99,235,0.25); }}

    /* ── Digital Twin Profile Card ── */
    .twin-card {{
      background: linear-gradient(135deg, rgba(139,92,246,0.1) 0%, rgba(37,99,235,0.07) 50%, rgba(6,182,212,0.05) 100%);
      border: 1px solid rgba(139,92,246,0.3);
      border-radius: var(--radius-lg);
      padding: 2rem;
      position: relative;
      overflow: hidden;
      margin-bottom: 1.5rem;
    }}
    .twin-card::before {{
      content: '';
      position: absolute; top: -40px; right: -40px;
      width: 200px; height: 200px;
      background: radial-gradient(circle, rgba(139,92,246,0.12) 0%, transparent 70%);
      pointer-events: none;
    }}
    .twin-header {{ display: flex; align-items: center; gap: 14px; margin-bottom: 1.8rem; }}
    .twin-avatar {{
      width: 56px; height: 56px; border-radius: 50%;
      background: linear-gradient(135deg, var(--violet) 0%, var(--blue) 100%);
      display: flex; align-items: center; justify-content: center;
      font-size: 1.5rem;
      box-shadow: 0 0 24px rgba(139,92,246,0.4);
    }}
    .twin-title {{ font-size: 1.1rem; font-weight: 700; color: var(--text-pri); }}
    .twin-sub   {{ font-size: 0.8rem; color: var(--text-mute); margin-top: 2px; }}
    .twin-grid  {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }}
    .twin-metric {{
      background: rgba(0,0,0,0.02);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 14px 12px;
      text-align: center;
    }}
    .twin-metric-val  {{ font-size: 1.4rem; font-weight: 700; margin-bottom: 4px; }}
    .twin-metric-label {{ font-size: 0.68rem; font-weight: 600; color: var(--text-mute); text-transform: uppercase; letter-spacing: 0.06em; }}
    .grade-badge {{
      display: inline-block; padding: 2px 12px; border-radius: 99px;
      font-size: 1.1rem; font-weight: 800;
    }}
    .grade-a {{ background: rgba(16,185,129,0.15); color: var(--green); border: 1px solid rgba(16,185,129,0.3); }}
    .grade-b {{ background: rgba(6,182,212,0.15); color: var(--cyan); border: 1px solid rgba(6,182,212,0.3); }}
    .grade-c {{ background: rgba(245,158,11,0.15); color: var(--amber); border: 1px solid rgba(245,158,11,0.3); }}
    .grade-d {{ background: rgba(239,68,68,0.15); color: var(--red); border: 1px solid rgba(239,68,68,0.3); }}

    /* ── Step Workflow Indicator ── */
    .workflow-bar {{
      display: flex;
      align-items: center;
      gap: 0;
      margin-bottom: 2rem;
      background: var(--bg-surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 20px;
      overflow-x: auto;
    }}
    .workflow-step {{
      display: flex;
      flex-direction: column;
      align-items: center;
      min-width: 80px;
      position: relative;
      flex: 1;
    }}
    .workflow-step:not(:last-child)::after {{
      content: '→';
      position: absolute;
      right: -10px; top: 8px;
      color: var(--text-mute);
      font-size: 1rem;
    }}
    .workflow-step-num {{
      width: 28px; height: 28px; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 0.75rem; font-weight: 700;
      margin-bottom: 5px;
    }}
    .workflow-step-num.active {{ background: var(--blue); color: white; box-shadow: 0 0 12px rgba(37,99,235,0.5); }}
    .workflow-step-num.done   {{ background: var(--green); color: white; }}
    .workflow-step-num.pending {{ background: rgba(0,0,0,0.06); color: var(--text-mute); border: 1px solid var(--border); }}
    .workflow-step-label {{
      font-size: 0.65rem; font-weight: 600; color: var(--text-mute);
      text-align: center; text-transform: uppercase; letter-spacing: 0.05em;
    }}
    .workflow-step-label.active {{ color: var(--blue); }}
    .workflow-step-label.done   {{ color: var(--green); }}

    /* ── Anomaly card ── */
    .anomaly-card {{
      background: rgba(239,68,68,0.04);
      border: 1px solid rgba(239,68,68,0.18);
      border-radius: var(--radius);
      padding: 1.5rem;
    }}
    .anomaly-header {{ display: flex; align-items: center; gap: 10px; margin-bottom: 1rem; }}
    .anomaly-title  {{ font-size: 1rem; font-weight: 600; color: var(--text-pri); flex: 1; }}
    .sev-grid {{ display: grid; grid-template-columns: repeat(3,1fr); gap: 10px; margin-bottom: 1.2rem; }}
    .sev-item {{ text-align: center; background: rgba(0,0,0,0.1); border-radius: var(--radius-sm); padding: 12px 8px; border: 1px solid var(--border); }}
    .sev-count {{ font-size: 1.5rem; font-weight: 700; }}
    .sev-label {{ font-size: 0.68rem; font-weight: 600; color: var(--text-mute); text-transform: uppercase; margin-top: 4px; }}
    .sev-high   {{ color: var(--red); }}
    .sev-medium {{ color: var(--amber); }}
    .sev-low    {{ color: var(--blue); }}

    /* ── Report Center Cards ── */
    .report-card {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.4rem;
      transition: all 0.25s ease;
      height: 100%;
      cursor: pointer;
    }}
    .report-card:hover {{
      border-color: rgba(37,99,235,0.4);
      box-shadow: var(--shadow-md);
      transform: translateY(-3px);
    }}
    .report-card-icon  {{ font-size: 2.2rem; margin-bottom: 0.8rem; }}
    .report-card-title {{ font-size: 1rem; font-weight: 700; color: var(--text-pri); margin-bottom: 0.4rem; }}
    .report-card-desc  {{ font-size: 0.82rem; color: var(--text-sec); line-height: 1.55; margin-bottom: 1.1rem; }}
    .report-card-meta  {{ font-size: 0.72rem; color: var(--text-mute); }}

    /* ── Settings section ── */
    .settings-section {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.5rem;
      margin-bottom: 1.25rem;
    }}
    .settings-section-title {{
      font-size: 0.75rem; font-weight: 700; letter-spacing: 0.08em;
      text-transform: uppercase; color: var(--text-mute); margin-bottom: 1rem;
      padding-bottom: 0.75rem; border-bottom: 1px solid var(--border);
    }}

    /* ── Login page ── */
    .login-wrapper {{
      min-height: 30vh; display: flex; flex-direction: column;
      align-items: center; justify-content: center; padding: 3rem 1rem 2rem;
    }}
    .login-logo-ring {{
      width: 72px; height: 72px; border-radius: 50%;
      background: linear-gradient(135deg, var(--blue) 0%, var(--cyan) 100%);
      display: flex; align-items: center; justify-content: center;
      font-size: 2rem;
      box-shadow: 0 0 40px rgba(37,99,235,0.5), 0 0 80px rgba(37,99,235,0.15);
      margin-bottom: 1.4rem;
      animation: logo-pulse 3s ease-in-out infinite;
    }}
    @keyframes logo-pulse {{
      0%, 100% {{ box-shadow: 0 0 40px rgba(37,99,235,0.5), 0 0 80px rgba(37,99,235,0.15); }}
      50% {{ box-shadow: 0 0 60px rgba(37,99,235,0.7), 0 0 100px rgba(37,99,235,0.25); }}
    }}
    .login-hero-title {{
      font-size: 3.2rem; font-weight: 800; letter-spacing: -0.035em;
      background: linear-gradient(135deg, #f1f5f9 0%, #93c5fd 40%, #67e8f9 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
      text-align: center; margin-bottom: 0.5rem;
    }}
    .login-hero-sub {{
      font-size: 1rem; color: var(--text-sec); text-align: center;
      max-width: 440px; margin: 0 auto 2.5rem; line-height: 1.65;
    }}

    /* ── Buttons (main) ── */
    .stButton > button {{
      background: linear-gradient(135deg, var(--blue) 0%, #1d4ed8 100%) !important;
      color: white !important;
      border: none !important;
      border-radius: var(--radius-sm) !important;
      font-family: 'Inter', sans-serif !important;
      font-weight: 600 !important;
      font-size: 0.875rem !important;
      padding: 0.55rem 1.4rem !important;
      transition: all 0.2s ease !important;
      box-shadow: 0 2px 10px rgba(37,99,235,0.15) !important;
    }}
    .stButton > button:hover {{
      transform: translateY(-1px) !important;
      box-shadow: 0 6px 20px rgba(37,99,235,0.25) !important;
      background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%) !important;
    }}
    .stButton > button:active {{
      transform: translateY(0) !important;
    }}

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {{
      border-radius: var(--radius-sm) !important;
      border: 1px solid var(--border) !important;
      padding: 4px !important;
      gap: 2px !important;
    }}
    .stTabs [data-baseweb="tab"] {{
      border-radius: 6px !important;
      color: var(--text-mute) !important;
      font-family: 'Inter', sans-serif !important;
      font-size: 0.875rem !important;
      font-weight: 500 !important;
      padding: 8px 18px !important;
      border: none !important;
      background: transparent !important;
      transition: color 0.15s !important;
    }}

    /* ── Inputs ── */
    .stTextInput input, .stNumberInput input {{
      background: var(--bg-surface) !important;
      border: 1px solid var(--border) !important;
      border-radius: var(--radius-sm) !important;
      color: var(--text-pri) !important;
      font-family: 'Inter', sans-serif !important;
    }}
    .stTextInput input:focus, .stNumberInput input:focus {{
      border-color: var(--blue) !important;
      box-shadow: 0 0 0 2px rgba(37,99,235,0.12) !important;
    }}

    /* ── Selectbox ── */
    [data-baseweb="select"] {{
      background: var(--bg-surface) !important;
      border-color: var(--border) !important;
      border-radius: var(--radius-sm) !important;
    }}
    [data-baseweb="select"] * {{ color: var(--text-pri) !important; }}

    /* ── Slider ── */
    .stSlider [data-baseweb="slider"] div[role="slider"] {{
      background: var(--blue) !important;
    }}

    /* ── Chat messages ── */
    [data-testid="stChatMessage"] {{
      background: var(--bg-card) !important;
      border: 1px solid var(--border) !important;
      border-radius: var(--radius) !important;
      margin-bottom: 0.75rem !important;
      padding: 1rem 1.25rem !important;
    }}

    /* ── Download button ── */
    .stDownloadButton > button {{
      background: rgba(16,185,129,0.09) !important;
      border: 1px solid rgba(16,185,129,0.28) !important;
      color: var(--green) !important;
      border-radius: var(--radius-sm) !important;
      font-weight: 600 !important;
    }}
    .stDownloadButton > button:hover {{
      background: rgba(16,185,129,0.18) !important;
      border-color: rgba(16,185,129,0.5) !important;
      transform: translateY(-1px) !important;
    }}

    /* ── Expander ── */
    [data-testid="stExpander"] {{
      background: var(--bg-card) !important;
      border: 1px solid var(--border) !important;
      border-radius: var(--radius-sm) !important;
    }}

    /* ── Dataframe ── */
    [data-testid="stDataFrame"] {{
      border: 1px solid var(--border) !important;
      border-radius: var(--radius-sm) !important;
      overflow: hidden;
    }}

    /* ── Alert / info boxes ── */
    .stAlert {{
      border-radius: var(--radius-sm) !important;
      border: 1px solid var(--border) !important;
    }}

    /* ── Divider ── */
    hr {{ border-color: rgba(255,255,255,0.06) !important; margin: 1.5rem 0 !important; }}

    /* ── Quick action pills (AI advisor) ── */
    .quick-pill {{
      display: inline-flex; align-items: center; gap: 6px;
      background: rgba(37,99,235,0.09); border: 1px solid rgba(37,99,235,0.22);
      color: #60a5fa; border-radius: 99px;
      padding: 7px 16px; font-size: 0.83rem; font-weight: 500;
      cursor: pointer; transition: all 0.18s; white-space: nowrap;
      margin: 3px;
    }}
    .quick-pill:hover {{
      background: rgba(37,99,235,0.18); border-color: rgba(37,99,235,0.5);
      transform: translateY(-1px);
    }}

    /* ── Spinner overlay ── */
    [data-testid="stSpinner"] {{ color: var(--blue) !important; }}

    /* ── Progress bar ── */
    .stProgress > div > div > div > div {{ background: linear-gradient(90deg, var(--blue), var(--cyan)) !important; }}

    /* ── Toggle ── */
    [data-testid="stToggle"] [role="switch"][aria-checked="true"] {{
      background: var(--blue) !important;
    }}

    /* ── File uploader ── */
    [data-testid="stFileUploader"] {{
      background: var(--bg-surface) !important;
      border: 2px dashed rgba(37,99,235,0.25) !important;
      border-radius: var(--radius) !important;
      transition: border-color 0.2s !important;
    }}
    [data-testid="stFileUploader"]:hover {{
      border-color: rgba(37,99,235,0.5) !important;
    }}

    /* ── Checkbox ── */
    [data-testid="stCheckbox"] label {{ color: var(--text-sec) !important; }}

    /* ── Chat input ── */
    [data-testid="stChatInput"] textarea {{
      background: var(--bg-surface) !important;
      border: 1px solid var(--border) !important;
      border-radius: var(--radius-sm) !important;
      color: var(--text-pri) !important;
      font-family: 'Inter', sans-serif !important;
    }}
    [data-testid="stChatInput"] textarea:focus {{
      border-color: var(--blue) !important;
      box-shadow: 0 0 0 2px rgba(37,99,235,0.12) !important;
    }}

    /* ── Suggested questions chips ── */
    .suggest-chips {{
      display: flex; flex-wrap: wrap; gap: 8px;
      padding: 1rem 1.2rem;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      margin-bottom: 1rem;
    }}
    .suggest-label {{
      font-size: 0.7rem; font-weight: 700; color: var(--text-mute);
      text-transform: uppercase; letter-spacing: 0.07em;
      width: 100%; margin-bottom: 4px;
    }}

    </style>
    """, unsafe_allow_html=True)
