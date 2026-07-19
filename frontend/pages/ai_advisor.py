"""BhumiVolt AI — AI Energy Advisor Chatbot Page"""
import streamlit as st
from datetime import datetime

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header


_SUGGESTED_QUESTIONS = [
    "Why did my electricity bill increase this month?",
    "What appliances are consuming the most energy?",
    "How can I reduce my carbon footprint by 30%?",
    "What are the best off-peak hours to shift my usage?",
    "Explain my energy efficiency score",
    "Compare my usage to similar households",
    "What is the forecast for next month's bill?",
    "How does weather affect my energy consumption?",
]

_QUICK_ACTIONS = [
    ("📈 Forecast", "Show me my consumption forecast for next 30 days"),
    ("💰 Reduce Bill", "Give me personalised advice on reducing my electricity bill"),
    ("🌱 Carbon", "How can I reduce my monthly carbon footprint?"),
    ("⚡ Peak Hours", "What are my peak energy usage hours and how to shift them?"),
    ("📊 Compare", "Compare my current usage with last month and similar households"),
    ("💡 Tips", "Give me 5 actionable energy saving tips based on my profile"),
]


def show_ai_advisor_page() -> None:
    section_header(
        "AI Energy Advisor",
        "Your intelligent energy assistant — ask anything about your bills, forecasts, carbon footprint, or savings.",
        "🤖",
    )

    # ── Session State Init ────────────────────────────────────────────────────
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "chat_loaded" not in st.session_state:
        st.session_state.chat_loaded = False

    # ── Load history ──────────────────────────────────────────────────────────
    if not st.session_state.chat_loaded:
        with st.spinner("Loading conversation history…"):
            try:
                hist = APIClient.get_chat_history()
                if hist:
                    st.session_state.chat_messages = [
                        {"role": h["sender"], "content": h["message"]} for h in hist
                    ]
                else:
                    st.session_state.chat_messages = [{
                        "role": "advisor",
                        "content": (
                            "👋 Hello! I'm your **BhumiVolt AI Energy Advisor**.\n\n"
                            "I can analyse your household energy metrics, electricity bills, weather correlations, "
                            "and carbon footprint to give you personalised, actionable recommendations.\n\n"
                            "Try a **Quick Action** below, pick a **Suggested Question**, or type your own question!"
                        ),
                    }]
                st.session_state.chat_loaded = True
            except Exception:
                st.session_state.chat_messages = [{
                    "role": "advisor",
                    "content": "👋 Welcome! I'm your BhumiVolt AI Energy Advisor. How can I help you today?",
                }]
                st.session_state.chat_loaded = True

    # ── Helper: send message ──────────────────────────────────────────────────
    def send_message(text: str) -> None:
        if not text.strip():
            return
        st.session_state.chat_messages.append({"role": "user", "content": text})
        try:
            with st.spinner("AI Advisor is analysing…"):
                res = APIClient.send_chat_message(text)
                st.session_state.chat_messages.append({"role": "advisor", "content": res["message"]})
        except Exception as e:
            st.session_state.chat_messages.append({
                "role": "advisor",
                "content": f"⚠️ Unable to reach the advisor API: {str(e)}. Please check backend status.",
            })

    # ── Quick Actions ─────────────────────────────────────────────────────────
    st.markdown("**⚡ Quick Actions**")
    qa_cols = st.columns(len(_QUICK_ACTIONS))
    for col, (label, prompt) in zip(qa_cols, _QUICK_ACTIONS):
        with col:
            if st.button(label, use_container_width=True, key=f"qa_{label}"):
                send_message(prompt)
                st.rerun()

    # ── Suggested Questions ────────────────────────────────────────────────────
    st.markdown("""
    <div class="suggest-chips">
      <div class="suggest-label">💬 Suggested Questions — click to ask</div>
    </div>
    """, unsafe_allow_html=True)

    suggest_cols = st.columns(4)
    for i, question in enumerate(_SUGGESTED_QUESTIONS):
        with suggest_cols[i % 4]:
            if st.button(f"💬 {question[:40]}…" if len(question) > 40 else f"💬 {question}",
                         key=f"sq_{i}", use_container_width=True):
                send_message(question)
                st.rerun()

    st.markdown("---")

    # ── Chat Container ─────────────────────────────────────────────────────────
    for m in st.session_state.chat_messages:
        role = m["role"]
        avatar = "🤖" if role == "advisor" else "👤"
        with st.chat_message(role, avatar=avatar):
            st.markdown(m["content"])

    # ── Chat Input ─────────────────────────────────────────────────────────────
    user_input = st.chat_input("Ask me anything about your energy usage, bills, or carbon footprint…")
    if user_input:
        send_message(user_input)
        st.rerun()

    # ── Action Buttons ─────────────────────────────────────────────────────────
    st.markdown("---")
    act1, act2, act3 = st.columns(3)

    with act1:
        # Export chat as text file
        chat_lines = []
        for m in st.session_state.chat_messages:
            tag = "AI Advisor" if m["role"] == "advisor" else "You"
            chat_lines.append(f"[{tag}]\n{m['content']}\n" + "-" * 40)
        chat_export = "\n\n".join(chat_lines)
        st.download_button(
            "📥 Export Chat Log",
            data=chat_export,
            file_name=f"BhumiVolt_Advisor_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    with act2:
        if st.button("🗑 Clear Chat History", use_container_width=True):
            with st.spinner("Clearing conversation…"):
                try:
                    APIClient.clear_chat_history()
                except Exception:
                    pass
                st.session_state.chat_messages = [{
                    "role": "advisor",
                    "content": "👋 Chat cleared. I'm ready to help — what would you like to know?",
                }]
                st.success("Chat cleared!")
                st.rerun()

    with act3:
        msg_count = len(st.session_state.chat_messages)
        st.markdown(f"""
        <div style="padding:0.75rem 1rem;background:rgba(255,255,255,0.02);border:1px solid var(--border);
            border-radius:var(--radius-sm);text-align:center;">
          <div style="font-size:0.68rem;font-weight:700;color:var(--text-mute);text-transform:uppercase;letter-spacing:0.06em;">Messages</div>
          <div style="font-size:1.4rem;font-weight:700;color:var(--text-pri);">{msg_count}</div>
        </div>
        """, unsafe_allow_html=True)
