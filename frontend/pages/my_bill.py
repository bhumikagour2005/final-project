"""BhumiVolt AI — My Electricity Bill Page with Step Workflow"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

from frontend.utils.api import APIClient
from frontend.styles.theme import section_header, kpi_card, plotly_dark_layout

_BILLING_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

def _workflow_bar(active_step: int) -> None:
    """Render a step progress workflow indicator."""
    steps = ["Upload Document", "OCR Extraction", "Preview & Verify", "AI Prediction", "Download PDF"]
    items = []
    # Map active_step to the 5 indicators
    for i, step in enumerate(steps, start=1):
        if i < active_step:
            cls = "done"
            num = "✓"
        elif i == active_step:
            cls = "active"
            num = str(i)
        else:
            cls = "pending"
            num = str(i)
        items.append(
            f'<div class="workflow-step">'
            f'<div class="workflow-step-num {cls}">{num}</div>'
            f'<div class="workflow-step-label {cls}">{step}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="workflow-bar">{"".join(items)}</div>', unsafe_allow_html=True)


def _render_prediction_results(pred: dict) -> None:
    """Render the prediction results dashboard."""
    st.markdown("---")
    st.markdown("### 📊 AI Analysis Results")

    # ── Result KPI Cards ──────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card(
            "Projected Units", f"{pred['next_month_units']:.1f} kWh",
            "▲ Seasonality adjusted", "neutral", "⚡"
        ), unsafe_allow_html=True)
    with c2:
        inc = pred.get("expected_increase", 0)
        dec = pred.get("expected_decrease", 0)
        delta_str = f"▲ £{inc:.2f} increase" if inc > 0 else f"▼ £{dec:.2f} saving"
        dt = "warn" if inc > 0 else "up"
        st.markdown(kpi_card("Projected Bill", f"£{pred['next_month_bill']:.2f}", delta_str, dt, "💷", "#f59e0b"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card(
            "Carbon Emission", f"{pred['predicted_carbon_emission']:.1f} kg",
            "0.245 kgCO₂/kWh factor", "neutral", "🌱", "#10b981"
        ), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card(
            "Monthly Saving", f"£{pred['monthly_saving']:.2f}",
            "Based on active tips", "up", "💰", "#10b981"
        ), unsafe_allow_html=True)

    # ── Gauges + Bar Chart ────────────────────────────────────────────────────
    vis_col1, vis_col2 = st.columns(2)

    with vis_col1:
        st.markdown("#### ⚡ BhumiVolt AI Score Ratings")
        fig = go.Figure()
        for i, (val, label, color) in enumerate([
            (pred["energy_score"], "Energy Score", "#2563eb"),
            (pred["carbon_score"], "Carbon Score", "#10b981"),
            (pred["efficiency_score"], "Efficiency Score", "#ec4899"),
        ]):
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=val,
                title={"text": label, "font": {"color": "#94a3b8", "size": 12}},
                domain={"x": [i / 3.0, (i + 1) / 3.0 - 0.02], "y": [0, 1]},
                number={"font": {"color": "#f1f5f9", "size": 20}},
                gauge={
                    "axis": {"range": [0, 100], "tickfont": {"size": 9, "color": "#64748b"}},
                    "bar": {"color": color, "thickness": 0.3},
                    "steps": [
                        {"range": [0, 50], "color": "rgba(239,68,68,0.07)"},
                        {"range": [50, 80], "color": "rgba(245,158,11,0.07)"},
                        {"range": [80, 100], "color": "rgba(16,185,129,0.07)"},
                    ],
                },
            ))
        fig.update_layout(**plotly_dark_layout(height=210, margin=dict(l=10, r=10, t=40, b=10)))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(f"**Peak Usage:** `{pred.get('peak_consumption_hours', 'Evening 6–9 PM')}`")

    with vis_col2:
        st.markdown("#### 📊 Bill Cost Comparison")
        c_bill = st.session_state.get("current_comparison_bill", 80.0)
        p_bill = pred["next_month_bill"]
        comp_df = pd.DataFrame({
            "Month": ["Current Month", "Projected Month"],
            "Bill (£)": [c_bill, p_bill],
        })
        fig_bar = px.bar(comp_df, x="Month", y="Bill (£)", color="Month",
                         color_discrete_sequence=["#38bdf8", "#6366f1"])
        fig_bar.update_layout(**plotly_dark_layout(height=220, margin=dict(l=10, r=10, t=10, b=10),
                                                    showlegend=False))
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Recommendations ────────────────────────────────────────────────────────
    rec_col1, rec_col2 = st.columns([2, 1])
    with rec_col1:
        st.markdown("#### 💡 AI Savings Recommendations")
        for r in pred.get("recommendations", []):
            st.markdown(f"""
            <div class="card" style="border-left:4px solid #10b981;margin-bottom:0.75rem;">
              <span style="font-size:0.72rem;font-weight:700;color:#10b981;text-transform:uppercase;letter-spacing:0.06em;">{r['category']}</span>
              <p style="margin:0.3rem 0 0.4rem;color:var(--text-pri);font-size:0.92rem;">{r['recommendation_text']}</p>
              <div style="font-size:0.8rem;color:var(--text-mute);">
                Savings: <strong style="color:#10b981;">£{r['potential_savings']:.2f}/yr</strong> &nbsp;|&nbsp;
                CO₂ offset: <strong style="color:#10b981;">{r['carbon_reduction']:.1f} kg/yr</strong>
              </div>
            </div>
            """, unsafe_allow_html=True)

    with rec_col2:
        st.markdown("#### 📄 Generate PDF Report")
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.write("Compile all prediction results, gauges, charts, and recommendations into a professional PDF audit.")
        pred_id = pred.get("prediction_id")
        if pred_id:
            if st.button("📥 Generate Report PDF", use_container_width=True):
                with st.spinner("Compiling ReportLab document…"):
                    try:
                        APIClient.generate_bill_report(pred_id)
                        pdf_data = APIClient.download_bill_report(pred_id)
                        st.download_button(
                            "📥 Save PDF",
                            data=pdf_data,
                            file_name=f"BhumiVolt_Report_{pred_id}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                        st.success("PDF generated successfully!")
                    except Exception as ex:
                        st.error(f"Error: {str(ex)}")
        else:
            st.info("Submit the form to enable PDF generation.")
        st.markdown("</div>", unsafe_allow_html=True)


def show_my_bill_page() -> None:
    section_header(
        "My Electricity Bill",
        "Upload your utility statement for OCR extraction, or enter details manually for AI-powered bill analysis.",
        "🏠",
    )

    # ── Mode Tabs ─────────────────────────────────────────────────────────────
    tab_upload, tab_manual, tab_history = st.tabs([
        "📤 Upload Bill", "✍️ Manual Entry", "📜 Prediction History",
    ])

    # ── UPLOAD TAB ────────────────────────────────────────────────────────────
    with tab_upload:
        if "upload_workflow_step" not in st.session_state:
            st.session_state.upload_workflow_step = 1

        step = st.session_state.upload_workflow_step
        _workflow_bar(active_step=step)

        if step == 1:
            st.markdown("#### 📤 Upload Your Utility Statement")
            st.markdown(
                "Supported formats: **PDF**, **CSV**, **Excel (.xlsx/.xls)**, **PNG**, **JPG**, **JPEG**. "
                "The AI will OCR and extract bill parameters automatically."
            )
            uploaded_file = st.file_uploader(
                "Drop your bill here or click to browse",
                type=["pdf", "csv", "xlsx", "xls", "png", "jpg", "jpeg"],
                label_visibility="collapsed",
            )
            if uploaded_file is not None:
                st.session_state.uploaded_file_bytes = uploaded_file.read()
                st.session_state.extracted_filename = uploaded_file.name
                st.session_state.upload_workflow_step = 2
                st.rerun()

        elif step == 2:
            st.markdown("#### 🧠 AI Statement Parsing")
            with st.spinner("Uploading and running OCR extraction…"):
                try:
                    res = APIClient.upload_bill(st.session_state.extracted_filename, st.session_state.uploaded_file_bytes)
                    st.session_state.extracted_data = res
                    st.session_state.upload_workflow_step = 3
                    st.success("🎉 OCR parsing complete!")
                    st.rerun()
                except Exception as e:
                    st.error(f"OCR Extraction failed: {str(e)}")
                    if st.button("↩ Try Uploading Again"):
                        st.session_state.upload_workflow_step = 1
                        st.rerun()

        elif step == 3 or step == 4:
            ext_data = st.session_state.get("extracted_data", {})
            st.markdown("#### 🔍 Preview & Verify Extracted Parameters")
            if ext_data.get("ocr_success"):
                st.success("🎉 OCR successfully extracted parameters. Please verify or update below.")
            else:
                st.warning("⚠️ OCR could not fully parse. Please enter parameters manually.")
                
            with st.form("verify_upload_form"):
                col_e1, col_e2, col_e3 = st.columns(3)
                with col_e1:
                    idx = _BILLING_MONTHS.index(ext_data.get("billing_month")) if ext_data.get("billing_month") in _BILLING_MONTHS else 0
                    v_month = st.selectbox("Billing Month", _BILLING_MONTHS, index=idx)
                    v_period = st.text_input("Billing Period", value=ext_data.get("billing_period") or "Current Period")
                with col_e2:
                    v_amount = st.number_input("Bill Amount (£)", min_value=0.0, value=float(ext_data.get("bill_amount") or 0.0), step=1.0)
                    v_consumer = st.text_input("Consumer Number", value=ext_data.get("consumer_number") or "N/A")
                with col_e3:
                    v_units = st.number_input("Units Consumed (kWh)", min_value=0.0, value=float(ext_data.get("units_consumed") or 0.0), step=10.0)
                    v_reading = st.number_input("Meter Reading", min_value=0.0, value=float(ext_data.get("meter_reading") or 0.0), step=10.0)

                st.markdown("#### 🏠 Household Composition Profile")
                col_h1, col_h2, col_h3 = st.columns(3)
                with col_h1:
                    city = st.text_input("City", value="London")
                    state = st.text_input("State/Province", value="Greater London")
                    house_type = st.selectbox("House Type", ["Apartment", "Detached House", "Semi-Detached House", "Terraced House"])
                with col_h2:
                    family_members = st.number_input("Family Members", min_value=1, max_value=20, value=3)
                    occupancy = st.selectbox("Occupancy", ["Low", "Medium", "High"])
                    avg_daily = st.slider("Avg Daily Usage (kWh)", 1.0, 100.0, 12.8, step=0.1)
                with col_h3:
                    solar = st.checkbox("Solar Panels Installed")
                    num_acs = st.number_input("Air Conditioners", min_value=0, max_value=10, value=1)
                    num_fans = st.number_input("Ceiling Fans", min_value=0, max_value=30, value=5)
                    num_fridge = st.number_input("Refrigerators", min_value=0, max_value=10, value=1)
                    num_geyser = st.number_input("Water Geysers", min_value=0, max_value=10, value=1)
                    num_washing = st.number_input("Washing Machines", min_value=0, max_value=10, value=1)
                    num_evs = st.number_input("Electric Vehicles", min_value=0, max_value=5, value=0)

                submit_verify = st.form_submit_button("🚀 Confirm & Run AI Predictor", use_container_width=True)
                
            if submit_verify:
                st.session_state.verify_payload = {
                    "file_name": ext_data.get("file_name", "unknown"),
                    "file_path": ext_data.get("file_path", ""),
                    "billing_month": v_month,
                    "bill_amount": v_amount,
                    "units_consumed": v_units,
                    "billing_period": v_period,
                    "consumer_number": v_consumer,
                    "meter_reading": v_reading,
                    "city": city,
                    "state": state,
                    "family_members": family_members,
                    "num_acs": num_acs,
                    "num_fans": num_fans,
                    "num_refrigerators": num_fridge,
                    "num_geysers": num_geyser,
                    "num_washing_machines": num_washing,
                    "num_evs": num_evs,
                    "solar_installed": solar,
                    "house_type": house_type,
                    "occupancy": occupancy,
                    "average_daily_usage": avg_daily,
                }
                st.session_state.current_comparison_bill = v_amount
                st.session_state.current_comparison_units = v_units
                st.session_state.upload_workflow_step = 5
                st.rerun()

        elif step == 5:
            st.markdown("#### 🔮 Running ML Predictors")
            with st.spinner("Applying regression forecasting models and computing score ratings…"):
                try:
                    payload = st.session_state.verify_payload
                    prediction = APIClient.predict_uploaded_bill(payload)
                    st.session_state.latest_prediction = prediction
                    st.session_state.upload_workflow_step = 6
                    st.success("✅ Prediction model completed!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Prediction modeling failed: {str(e)}")
                    if st.button("↩ Go Back to Edit"):
                        st.session_state.upload_workflow_step = 3
                        st.rerun()

        elif step >= 6:
            pred = st.session_state.get("latest_prediction")
            if pred:
                st.success("🎉 Bill analysis results loaded! View metrics below.")
                if st.button("🔄 Analyze Another Bill", use_container_width=True):
                    st.session_state.latest_prediction = None
                    st.session_state.upload_workflow_step = 1
                    st.rerun()
            else:
                st.error("No prediction results found.")
                if st.button("↩ Start Over"):
                    st.session_state.upload_workflow_step = 1
                    st.rerun()

    # ── MANUAL TAB ────────────────────────────────────────────────────────────
    with tab_manual:
        st.markdown("#### ✍️ Manual Bill Parameter Entry")
        with st.form("manual_entry_form"):
            st.markdown("##### 📝 Core Bill Details")
            col_m1, col_m2 = st.columns(2)
            with col_m1:
                m_bill = st.number_input("Current Bill Amount (£)", min_value=0.0, value=80.00, step=5.0)
                m_units = st.number_input("Monthly Units Consumed (kWh)", min_value=0.0, value=250.00, step=10.0)
            with col_m2:
                m_city = st.text_input("City Location", value="Birmingham")
                m_state = st.text_input("State / Region", value="West Midlands")

            st.markdown("##### 🏠 Household Composition")
            col_mf1, col_mf2, col_mf3 = st.columns(3)
            with col_mf1:
                m_house_type = st.selectbox("House Type", ["Apartment", "Detached House", "Semi-Detached House", "Terraced House"], key="m_house")
                m_members = st.number_input("Family Members", min_value=1, max_value=20, value=4, key="m_members")
                m_occupancy = st.selectbox("Occupancy", ["Low", "Medium", "High"], key="m_occ")
                m_avg_daily = st.slider("Avg Daily Usage (kWh)", 1.0, 100.0, 15.0, step=0.1, key="m_avg")
            with col_mf2:
                m_acs = st.number_input("Air Conditioners", min_value=0, max_value=10, value=1, key="m_acs")
                m_fans = st.number_input("Ceiling Fans", min_value=0, max_value=30, value=6, key="m_fans")
                m_fridge = st.number_input("Refrigerators", min_value=0, max_value=10, value=1, key="m_fridge")
            with col_mf3:
                m_geyser = st.number_input("Water Geysers", min_value=0, max_value=10, value=1, key="m_geyser")
                m_washing = st.number_input("Washing Machines", min_value=0, max_value=10, value=1, key="m_washing")
                m_evs = st.number_input("Electric Vehicles", min_value=0, max_value=5, value=0, key="m_evs")
                m_solar = st.checkbox("Solar Panels Installed", key="m_solar")

            submit_manual = st.form_submit_button("🚀 Run AI Analysis", use_container_width=True)

        if submit_manual:
            with st.spinner("Processing utility prediction matrices…"):
                try:
                    payload = {
                        "monthly_units": m_units,
                        "current_bill": m_bill,
                        "city": m_city,
                        "state": m_state,
                        "family_members": m_members,
                        "num_acs": m_acs,
                        "num_fans": m_fans,
                        "num_refrigerators": m_fridge,
                        "num_geysers": m_geyser,
                        "num_washing_machines": m_washing,
                        "num_evs": m_evs,
                        "solar_installed": m_solar,
                        "house_type": m_house_type,
                        "occupancy": m_occupancy,
                        "average_daily_usage": m_avg_daily,
                    }
                    prediction = APIClient.create_manual_bill(payload)
                    st.session_state.latest_prediction = prediction
                    st.session_state.current_comparison_bill = m_bill
                    st.session_state.current_comparison_units = m_units
                    st.success("✅ AI analysis complete!")
                except Exception as e:
                    st.error(f"Analysis failed: {str(e)}")

    # ── HISTORY TAB ────────────────────────────────────────────────────────────
    with tab_history:
        st.markdown("#### 📜 Past Prediction History")
        try:
            history = APIClient.get_bill_history()
            if history:
                hist_df = pd.DataFrame(history)
                display_cols = [c for c in [
                    "billing_month", "current_bill", "units_consumed",
                    "next_month_units", "next_month_bill", "efficiency_score",
                    "carbon_score", "energy_score", "created_at",
                ] if c in hist_df.columns]
                st.dataframe(hist_df[display_cols], use_container_width=True)

                selected_pred = st.selectbox(
                    "Select Prediction to Download PDF",
                    [f"Run #{h['id']} — {h.get('billing_month','?')} — Next Bill: £{h.get('next_month_bill',0):.2f}" for h in history],
                )
                if selected_pred and st.button("📥 Generate PDF for Selected Run"):
                    pred_id = int(selected_pred.split("#")[1].split(" ")[0])
                    with st.spinner("Generating PDF…"):
                        try:
                            APIClient.generate_bill_report(pred_id)
                            pdf_bytes = APIClient.download_bill_report(pred_id)
                            st.download_button("📥 Download PDF", data=pdf_bytes,
                                               file_name=f"BhumiVolt_Report_{pred_id}.pdf",
                                               mime="application/pdf")
                            st.success("PDF report ready for download!")
                        except Exception as ex:
                            st.error(str(ex))
            else:
                st.markdown("""
                <div class="card" style="text-align:center;padding:2.5rem;">
                  <div style="font-size:2.5rem;margin-bottom:0.8rem;">📭</div>
                  <div style="font-size:1rem;font-weight:600;color:var(--text-pri);">No History Yet</div>
                  <p style="color:var(--text-sec);margin:0.4rem 0 0;">Submit an analysis using the Upload or Manual Entry tabs to build your history.</p>
                </div>
                """, unsafe_allow_html=True)
        except Exception:
            st.info("Prediction history will appear here once the database is seeded.")

    # ── Results Section ────────────────────────────────────────────────────────
    pred = st.session_state.get("latest_prediction")
    if pred:
        _render_prediction_results(pred)
