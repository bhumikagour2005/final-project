import streamlit as st
import pandas as pd
from frontend.utils.api import APIClient

def show_recommendations_page():
    st.markdown("## 💡 AI-Powered Energy Recommendations")
    
    with st.spinner("Generating personalized energy advice..."):
        try:
            # Query backend suggestions based on overall settings
            recommendations = APIClient.get_recommendations(temp_max=14.5, daily_usage=12.8)
        except Exception as e:
            st.error(f"Failed to fetch recommendations: {str(e)}")
            recommendations = []

    # Fallback if empty
    if not recommendations:
        recommendations = [
            {
                "category": "Peak Shifting",
                "recommendation_text": "Tariff Management: Shift washing machine and dishwasher runs to off-peak periods (after 10 PM) to leverage cheaper tariffs.",
                "potential_savings": 30.00,
                "carbon_reduction": 8.0
            },
            {
                "category": "Behavioral Shift",
                "recommendation_text": "Phantom Loads: Turn off standby power devices (TV, consoles, PC) at the plug. Standby energy represents ~9% of daily load.",
                "potential_savings": 15.00,
                "carbon_reduction": 4.5
            },
            {
                "category": "Efficiency",
                "recommendation_text": "Upgrade to LED bulb lighting. LEDs use 80% less energy than halogen bulbs and last up to 10 times longer.",
                "potential_savings": 12.00,
                "carbon_reduction": 6.2
            }
        ]

    st.markdown("### Active Energy Saving Tips")
    
    total_savings = 0.0
    total_carbon = 0.0
    
    for idx, rec in enumerate(recommendations):
        category = rec["category"]
        text = rec["recommendation_text"]
        savings = rec["potential_savings"]
        carbon = rec["carbon_reduction"]
        
        # Color coding border based on category
        border_color = "#38bdf8"  # blue for efficiency
        if category == "Peak Shifting":
            border_color = "#ec4899"  # pink
        elif category == "Behavioral Shift":
            border_color = "#6366f1"  # indigo
            
        st.markdown(f"""
            <div class="card" style="border-left: 5px solid {border_color}; margin-bottom: 1.5rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                    <span style="background: rgba(255,255,255,0.08); color: #f8fafc; padding: 4px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600;">{category}</span>
                    <span style="color: #10b981; font-weight: 700; font-size: 1.1rem;">Est. Savings: £{savings:.2f}/yr</span>
                </div>
                <p style="font-size: 1.05rem; line-height: 1.5; color: #e2e8f0; margin-bottom: 1rem;">{text}</p>
                <div style="font-size: 0.9rem; color: #94a3b8; display: flex; gap: 15px;">
                    <span>🌱 CO₂ reduction: <strong>{carbon:.1f} kg/yr</strong></span>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        # Action button inside Streamlit
        if st.checkbox(f"Add to active savings plan (Tip #{idx+1})", key=f"rec_chk_{idx}"):
            total_savings += savings
            total_carbon += carbon

    st.write("---")
    
    # Selected recommendations dashboard summary
    if total_savings > 0:
        st.markdown("### 📈 My Saving Plan Projections")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            st.markdown(f"""
                <div class="card" style="background: rgba(16, 185, 129, 0.15); border: 1px solid rgba(16, 185, 129, 0.3);">
                    <div class="metric-title" style="color: #10b981;">Total Planned Cost Savings</div>
                    <div class="metric-value" style="color: #ffffff;">£{total_savings:.2f} / year</div>
                </div>
            """, unsafe_allow_html=True)
        with col_s2:
            st.markdown(f"""
                <div class="card" style="background: rgba(16, 185, 129, 0.15); border: 1px solid rgba(16, 185, 129, 0.3);">
                    <div class="metric-title" style="color: #10b981;">Total Planned Carbon Offset</div>
                    <div class="metric-value" style="color: #ffffff;">{total_carbon:.1f} kgCO₂ / year</div>
                </div>
            """, unsafe_allow_html=True)
