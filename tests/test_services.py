import pytest
from fastapi.testclient import TestClient

def test_utility_bill_calculation_success(client: TestClient):
    response = client.get("/api/v1/bill", params={
        "daily_usage": 10.0,
        "rate_per_kwh": 0.15,
        "standing_charge": 0.24
    })
    assert response.status_code == 200
    data = response.json()
    
    # Cost math
    # daily_cost = 10 * 0.15 + 0.24 = 1.74
    # monthly_bill = 1.74 * 30.4 = 52.896
    # yearly_bill = 1.74 * 365.25 = 635.535
    assert data["tariff_rate_kwh"] == 0.15
    assert data["standing_charge_day"] == 0.24
    assert data["current_daily_cost"] == 1.74
    assert data["current_monthly_bill"] == pytest.approx(52.896, abs=0.01) if 'pytest' in globals() else data["current_monthly_bill"]
    assert data["annual_saving_opportunity"] > 0

def test_carbon_footprint_calculation_success(client: TestClient):
    response = client.get("/api/v1/carbon", params={
        "daily_usage": 10.0,
        "carbon_intensity_factor": 0.25
    })
    assert response.status_code == 200
    data = response.json()
    
    # daily_co2 = 10 * 0.25 = 2.5 kg
    # yearly_co2 = 2.5 * 365.25 = 913.125 kg
    # equivalent_trees = 913.125 / 22 = 41.5
    assert data["daily_co2_kg"] == 2.5
    assert data["equivalent_trees_offset"] >= 41
    assert data["environmental_score"] > 50

def test_ai_recommendations_logic_success(client: TestClient):
    # Test high temp AC spike
    response_warm = client.get("/api/v1/recommendations", params={"temp_max": 28.0, "daily_usage": 12.0})
    assert response_warm.status_code == 200
    recs_warm = response_warm.json()
    assert any(r["category"] == "Appliance Optimization" and "air conditioning" in r["recommendation_text"] for r in recs_warm)
    
    # Test high usage peak shift
    response_heavy = client.get("/api/v1/recommendations", params={"temp_max": 15.0, "daily_usage": 22.0})
    assert response_heavy.status_code == 200
    recs_heavy = response_heavy.json()
    assert any(r["category"] == "Peak Shifting" for r in recs_heavy)
