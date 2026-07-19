import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import os

from backend.models.bill_models import BillPrediction, ChatHistory
from backend.services.bill_extractor import extract_from_text

def test_extract_from_text_regex():
    sample_text = """
    BhumiVolt AI Utility Bill Statement
    Consumer Number: ELEC-998822
    Billing Month: October
    Units Consumed: 320.5 kWh
    Bill Amount: £96.15
    Billing Period: 01/10/2026 to 31/10/2026
    Meter Reading: 4520.0
    """
    parsed = extract_from_text(sample_text)
    assert parsed["billing_month"] == "October"
    assert parsed["bill_amount"] == 96.15
    assert parsed["units_consumed"] == 320.5
    assert parsed["consumer_number"] == "ELEC-998822"
    assert parsed["billing_period"] == "01/10/2026 to 31/10/2026"
    assert parsed["meter_reading"] == 4520.0

def test_create_manual_bill_and_prediction(client: TestClient, db_session: Session):
    # Log in first
    login_res = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "admin123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "monthly_units": 200.0,
        "current_bill": 60.00,
        "city": "London",
        "state": "Greater London",
        "family_members": 2,
        "num_acs": 1,
        "num_fans": 3,
        "num_refrigerators": 1,
        "num_geysers": 1,
        "num_washing_machines": 1,
        "num_evs": 0,
        "solar_installed": True,
        "house_type": "Apartment",
        "occupancy": "Medium",
        "average_daily_usage": 8.5
    }

    # Hit /bill/manual endpoint
    response = client.post("/api/v1/bill/manual", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    
    assert "prediction_id" in data
    assert data["next_month_units"] > 0
    assert data["energy_score"] > 0
    assert data["carbon_score"] > 0
    assert data["efficiency_score"] > 0
    assert len(data["recommendations"]) > 0

    # Query DB to check if predictions are persisted
    pred = db_session.query(BillPrediction).filter(BillPrediction.user_id == 1).first()
    assert pred is not None
    assert pred.next_month_bill == data["next_month_bill"]

def test_chat_advisor_message(client: TestClient, db_session: Session):
    login_res = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "admin123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Query chatbot
    response = client.post("/api/v1/chat/message", json={"message": "how can i reduce my bill?"}, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["sender"] == "advisor"
    assert "reduce" in data["message"].lower() or "saving" in data["message"].lower()

    # Get history
    history_res = client.get("/api/v1/chat/history", headers=headers)
    assert history_res.status_code == 200
    hist = history_res.json()
    assert len(hist) >= 2 # User message + Advisor reply

    # Clear chat
    clear_res = client.delete("/api/v1/chat/clear", headers=headers)
    assert clear_res.status_code == 200
    
    # Check history is empty
    history_res_after = client.get("/api/v1/chat/history", headers=headers)
    assert len(history_res_after.json()) == 0

def test_generate_pdf_report_and_download(client: TestClient, db_session: Session):
    login_res = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "admin123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Seed mock prediction first
    payload = {
        "monthly_units": 200.0,
        "current_bill": 60.00,
        "city": "London",
        "state": "Greater London",
        "family_members": 2,
        "num_acs": 1,
        "num_fans": 3,
        "num_refrigerators": 1,
        "num_geysers": 1,
        "num_washing_machines": 1,
        "num_evs": 0,
        "solar_installed": True,
        "house_type": "Apartment",
        "occupancy": "Medium",
        "average_daily_usage": 8.5
    }
    pred_res = client.post("/api/v1/bill/manual", json=payload, headers=headers)
    pred_id = pred_res.json()["prediction_id"]

    # Generate pdf report
    report_res = client.post(f"/api/v1/bill/report/{pred_id}", headers=headers)
    assert report_res.status_code == 200
    assert report_res.json()["status"] == "success"
    
    # Download pdf report
    dl_res = client.get(f"/api/v1/bill/report/download/{pred_id}", headers=headers)
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
