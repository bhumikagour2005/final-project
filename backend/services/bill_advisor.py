from sqlalchemy.orm import Session
from datetime import datetime
from typing import Dict, Any, List
from loguru import logger

from backend.models.bill_models import BillPrediction, RecommendationHistory, EnergyScore
from backend.models.user import User

def compute_bill_predictions(
    db: Session,
    user_id: int,
    source_type: str,
    source_id: int,
    monthly_units: float,
    current_bill: float,
    city: str,
    state: str,
    family_members: int,
    num_acs: int,
    num_fans: int,
    num_refrigerators: int,
    num_geysers: int,
    num_washing_machines: int,
    num_evs: int,
    solar_installed: bool,
    house_type: str,
    occupancy: str,
    average_daily_usage: float
) -> Dict[str, Any]:
    """
    Computes energy scoring, forecasts next month's billing,
    calculates carbon footprints, and generates personalized recommendations.
    Persists findings to the database.
    """
    logger.info(f"Computing bill predictions for user {user_id} ({source_type} id {source_id})")

    # 1. Base unit rate (implied from current bill / monthly units or fallback)
    unit_rate = (current_bill / monthly_units) if monthly_units > 0 else 0.15
    if unit_rate < 0.05 or unit_rate > 1.00:
        unit_rate = 0.15 # Fallback standard UK rate

    # 2. Seasonality Factor & Next Month Units Prediction
    # High AC count increases consumption in summer; high geyser count increases in winter.
    # Current month placeholder calculation
    current_month = datetime.now().month
    is_summer = current_month in [5, 6, 7, 8]
    is_winter = current_month in [11, 12, 1, 2]

    appliance_adder = 1.0
    if is_summer:
        appliance_adder += (0.08 * num_acs)
    elif is_winter:
        appliance_adder += (0.10 * num_geysers)
        
    if num_evs > 0:
        appliance_adder += 0.15 # EV charging base load

    next_month_units = monthly_units * appliance_adder
    next_month_bill = next_month_units * unit_rate

    # Expected increase/decrease
    expected_increase = max(0.0, next_month_bill - current_bill)
    expected_decrease = max(0.0, current_bill - next_month_bill)

    # 3. Carbon Emissions (0.245 kgCO2/kWh standard)
    predicted_carbon_emission = next_month_units * 0.245

    # 4. Energy Efficiency Score Calculations
    # Energy Score (per person usage):
    daily_per_person = average_daily_usage / max(1, family_members)
    # Ideal is ~3-5 kWh per person daily
    energy_score = max(5, min(100, int(100 - (daily_per_person - 4.0) * 8)))

    # Carbon Score:
    # Average footprint is ~150 kgCO2 per month
    carbon_score = max(5, min(100, int(100 - (predicted_carbon_emission - 100.0) * 0.25)))

    # Efficiency Score:
    eff_base = 75
    if solar_installed:
        eff_base += 15
    if num_evs > 0:
        eff_base -= 5
    # Penalize for inefficient heavy appliance quantities
    eff_base -= (num_acs * 3)
    eff_base -= (num_geysers * 3)
    if occupancy.lower() == "high":
        eff_base -= 8
    elif occupancy.lower() == "low":
        eff_base += 5

    efficiency_score = max(5, min(100, eff_base))

    # 5. Peak Hours Classification
    if num_evs > 0:
        peak_consumption_hours = "10 PM - 2 AM (EV Charging)"
    elif num_acs > 1:
        peak_consumption_hours = "2 PM - 6 PM (AC Cooling Peak)"
    else:
        peak_consumption_hours = "6 PM - 9 PM (Evening Peak)"

    # 6. Generate Personalized Recommendations
    recs = []
    
    # Recommendation 1: Solar Offset or AC Optimization
    if solar_installed:
        recs.append({
            "category": "Solar Energy",
            "recommendation_text": "Maximize Solar Yield: Schedule heavy appliances (washing machine, dishwasher) during peak sunlight hours (11 AM - 3 PM) to leverage 100% free solar offsets.",
            "potential_savings": 45.0,
            "carbon_reduction": 18.5
        })
    elif num_acs > 0:
        recs.append({
            "category": "Appliance Optimization",
            "recommendation_text": "Optimize AC Runtime: Raise AC thermostat settings to 24°C. Reducing runtime by just 1 hour daily yields significant tariff relief.",
            "potential_savings": 35.0,
            "carbon_reduction": 14.0
        })

    # Recommendation 2: Peak Shifting
    if num_evs > 0:
        recs.append({
            "category": "Peak Shifting",
            "recommendation_text": "Smart EV Scheduling: Shift EV charging strictly to overnight hours (after 11 PM) to utilize cheaper super off-peak tariffs.",
            "potential_savings": 60.0,
            "carbon_reduction": 20.0
        })
    else:
        recs.append({
            "category": "Peak Shifting",
            "recommendation_text": "Shift Load to Off-Peak: Run laundry washes and dishwashing cycles after 10 PM or before 8 AM to avoid highest peak demand tariffs.",
            "potential_savings": 20.0,
            "carbon_reduction": 8.0
        })

    # Recommendation 3: Heavy Appliances (Geyser / Fridge)
    if num_geysers > 0:
        recs.append({
            "category": "Appliance Efficiency",
            "recommendation_text": "Geyser Thermostat: Lower water geyser thermostat temperature to 55°C and wrap the tank in an insulation jacket to prevent idle heat dissipation.",
            "potential_savings": 30.0,
            "carbon_reduction": 12.0
        })
    
    # Recommendation 4: Standby and General tips
    recs.append({
        "category": "Behavioral Shift",
        "recommendation_text": "Eliminate Standby Loads: Turn off idle electronics (game consoles, standby TVs, chargers) at the main socket. Phantom power accounts for ~9% of utility leakage.",
        "potential_savings": 15.0,
        "carbon_reduction": 5.0
    })

    # Total savings opportunity from all recommendations
    monthly_saving = sum(r["potential_savings"] for r in recs) / 12.0

    # 7. Persist to DB
    # Create BillPrediction entry
    prediction_record = BillPrediction(
        user_id=user_id,
        source_type=source_type,
        source_id=source_id,
        next_month_units=float(next_month_units),
        next_month_bill=float(next_month_bill),
        expected_increase=float(expected_increase),
        expected_decrease=float(expected_decrease),
        predicted_carbon_emission=float(predicted_carbon_emission),
        monthly_saving=float(monthly_saving),
        peak_consumption_hours=peak_consumption_hours,
        efficiency_score=float(efficiency_score),
        carbon_score=float(carbon_score),
        energy_score=float(energy_score)
    )
    db.add(prediction_record)
    db.commit()
    db.refresh(prediction_record)

    # Save RecommendationHistory
    for r in recs:
        rec_hist = RecommendationHistory(
            user_id=user_id,
            category=r["category"],
            recommendation_text=r["recommendation_text"],
            potential_savings=r["potential_savings"],
            carbon_reduction=r["carbon_reduction"]
        )
        db.add(rec_hist)

    # Save EnergyScore
    score_record = EnergyScore(
        user_id=user_id,
        energy_score=float(energy_score),
        carbon_score=float(carbon_score),
        efficiency_score=float(efficiency_score)
    )
    db.add(score_record)
    db.commit()

    return {
        "prediction_id": prediction_record.id,
        "next_month_units": next_month_units,
        "next_month_bill": next_month_bill,
        "expected_increase": expected_increase,
        "expected_decrease": expected_decrease,
        "predicted_carbon_emission": predicted_carbon_emission,
        "monthly_saving": monthly_saving,
        "peak_consumption_hours": peak_consumption_hours,
        "efficiency_score": efficiency_score,
        "carbon_score": carbon_score,
        "energy_score": energy_score,
        "recommendations": recs
    }
