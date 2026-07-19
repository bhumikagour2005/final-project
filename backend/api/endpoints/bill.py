import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from pydantic import BaseModel
from datetime import datetime

from backend.database.session import get_db
from backend.models.user import User
from backend.models.bill_models import BillUpload, ManualBillEntry, BillPrediction, RecommendationHistory
from backend.api.endpoints.auth import get_current_user
from backend.services.bill_extractor import extract_bill_details
from backend.services.bill_advisor import compute_bill_predictions
from backend.services.pdf_service import generate_bill_pdf
from backend.core.config import settings

router = APIRouter()

# Schema for Manual Bill Inputs
class ManualBillRequest(BaseModel):
    monthly_units: float
    current_bill: float
    city: str
    state: str
    family_members: int
    num_acs: int
    num_fans: int
    num_refrigerators: int
    num_geysers: int
    num_washing_machines: int
    num_evs: int
    solar_installed: bool
    house_type: str
    occupancy: str
    average_daily_usage: float

# Schema for Predict Request on Uploaded File
class PredictUploadRequest(BaseModel):
    file_name: str
    file_path: str
    billing_month: str
    bill_amount: float
    units_consumed: float
    billing_period: str
    consumer_number: str
    meter_reading: float
    # Household details
    city: str
    state: str
    family_members: int
    num_acs: int
    num_fans: int
    num_refrigerators: int
    num_geysers: int
    num_washing_machines: int
    num_evs: int
    solar_installed: bool
    house_type: str
    occupancy: str
    average_daily_usage: float

@router.post("/bill/upload", summary="Upload a statement document and extract details via OCR/heuristics")
async def upload_bill_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Accepts PDF, CSV, Excel, PNG, JPG, JPEG.
    Saves document locally and triggers OCR details extraction.
    """
    upload_dir = os.path.join(settings.DATASET_DIR, "..", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, f"user_{current_user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
    
    try:
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
        
    # Trigger extraction service
    try:
        extracted = extract_bill_details(file_path)
        extracted["file_path"] = file_path
        extracted["file_name"] = file.filename
        return extracted
    except Exception as e:
        # cleanup file on extraction failure
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Bill data extraction failed: {str(e)}")

@router.post("/bill/predict/upload", summary="Trigger predictions for an uploaded bill document")
def predict_uploaded_bill(
    request: PredictUploadRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Saves the verified bill upload metadata and triggers AI predictions.
    """
    # 1. Create upload entry in database
    upload_record = BillUpload(
        user_id=current_user.id,
        file_name=request.file_name,
        file_path=request.file_path,
        billing_month=request.billing_month,
        bill_amount=request.bill_amount,
        units_consumed=request.units_consumed,
        billing_period=request.billing_period,
        consumer_number=request.consumer_number,
        meter_reading=request.meter_reading
    )
    db.add(upload_record)
    db.commit()
    db.refresh(upload_record)

    # 2. Trigger advisor predictions
    try:
        predictions = compute_bill_predictions(
            db=db,
            user_id=current_user.id,
            source_type="upload",
            source_id=upload_record.id,
            monthly_units=request.units_consumed,
            current_bill=request.bill_amount,
            city=request.city,
            state=request.state,
            family_members=request.family_members,
            num_acs=request.num_acs,
            num_fans=request.num_fans,
            num_refrigerators=request.num_refrigerators,
            num_geysers=request.num_geysers,
            num_washing_machines=request.num_washing_machines,
            num_evs=request.num_evs,
            solar_installed=request.solar_installed,
            house_type=request.house_type,
            occupancy=request.occupancy,
            average_daily_usage=request.average_daily_usage
        )
        return predictions
    except Exception as e:
        db.delete(upload_record)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Bill prediction modeling failed: {str(e)}")

@router.post("/bill/manual", summary="Submit billing parameters manually and run predictions")
def create_manual_bill_prediction(
    request: ManualBillRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Receives manual entry, saves it, and calculates predictions.
    """
    # 1. Save manual input record
    manual_record = ManualBillEntry(
        user_id=current_user.id,
        monthly_units=request.monthly_units,
        current_bill=request.current_bill,
        city=request.city,
        state=request.state,
        family_members=request.family_members,
        num_acs=request.num_acs,
        num_fans=request.num_fans,
        num_refrigerators=request.num_refrigerators,
        num_geysers=request.num_geysers,
        num_washing_machines=request.num_washing_machines,
        num_evs=request.num_evs,
        solar_installed=request.solar_installed,
        house_type=request.house_type,
        occupancy=request.occupancy,
        average_daily_usage=request.average_daily_usage
    )
    db.add(manual_record)
    db.commit()
    db.refresh(manual_record)

    # 2. Run prediction pipeline
    try:
        predictions = compute_bill_predictions(
            db=db,
            user_id=current_user.id,
            source_type="manual",
            source_id=manual_record.id,
            monthly_units=request.monthly_units,
            current_bill=request.current_bill,
            city=request.city,
            state=request.state,
            family_members=request.family_members,
            num_acs=request.num_acs,
            num_fans=request.num_fans,
            num_refrigerators=request.num_refrigerators,
            num_geysers=request.num_geysers,
            num_washing_machines=request.num_washing_machines,
            num_evs=request.num_evs,
            solar_installed=request.solar_installed,
            house_type=request.house_type,
            occupancy=request.occupancy,
            average_daily_usage=request.average_daily_usage
        )
        return predictions
    except Exception as e:
        db.delete(manual_record)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Bill prediction modeling failed: {str(e)}")

@router.get("/bill/history", summary="Fetch authenticated user bill predictions history")
def get_prediction_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns lists of all previous bill predictions.
    """
    history = db.query(BillPrediction).filter(BillPrediction.user_id == current_user.id).order_by(BillPrediction.created_at.desc()).all()
    
    # Format and enrich with source information if available
    result = []
    for h in history:
        month = "N/A"
        amount = 0.0
        units = 0.0
        
        if h.source_type == "manual":
            source_rec = db.query(ManualBillEntry).filter(ManualBillEntry.id == h.source_id).first()
            if source_rec:
                month = "Manual Entry"
                amount = source_rec.current_bill
                units = source_rec.monthly_units
        else:
            source_rec = db.query(BillUpload).filter(BillUpload.id == h.source_id).first()
            if source_rec:
                month = source_rec.billing_month or "Uploaded Bill"
                amount = source_rec.bill_amount
                units = source_rec.units_consumed
                
        result.append({
            "id": h.id,
            "billing_month": month,
            "current_bill": amount,
            "units_consumed": units,
            "next_month_units": h.next_month_units,
            "next_month_bill": h.next_month_bill,
            "expected_increase": h.expected_increase,
            "expected_decrease": h.expected_decrease,
            "predicted_carbon_emission": h.predicted_carbon_emission,
            "monthly_saving": h.monthly_saving,
            "peak_consumption_hours": h.peak_consumption_hours,
            "efficiency_score": h.efficiency_score,
            "carbon_score": h.carbon_score,
            "energy_score": h.energy_score,
            "created_at": h.created_at
        })
    return result

@router.post("/bill/report/{prediction_id}", summary="Generate print-ready PDF report for energy analysis")
def generate_report_file(
    prediction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generates ReportLab PDF and saves it into reports/ folder.
    """
    pred = db.query(BillPrediction).filter(BillPrediction.id == prediction_id, BillPrediction.user_id == current_user.id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction record not found.")

    # Fetch corresponding source info
    bill_info = {}
    if pred.source_type == "manual":
        source = db.query(ManualBillEntry).filter(ManualBillEntry.id == pred.source_id).first()
        if source:
            bill_info = {
                "billing_month": "Current Month",
                "current_bill": source.current_bill,
                "units_consumed": source.monthly_units,
                "state": source.state
            }
    else:
        source = db.query(BillUpload).filter(BillUpload.id == pred.source_id).first()
        if source:
            bill_info = {
                "billing_month": source.billing_month,
                "current_bill": source.bill_amount,
                "units_consumed": source.units_consumed,
                "state": "N/A"
            }

    filename = f"BhumiVolt_Report_User_{current_user.id}_{prediction_id}.pdf"
    report_path = os.path.join(settings.REPORT_DIR, filename)
    
    try:
        generate_bill_pdf(pred, current_user.email, report_path, bill_info)
        return {
            "status": "success",
            "filename": filename,
            "download_url": f"/api/v1/bill/report/download/{prediction_id}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF report generation failed: {str(e)}")

@router.get("/bill/report/download/{prediction_id}", summary="Download energy audit PDF report")
def download_pdf_report(
    prediction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Serves the generated PDF report.
    """
    pred = db.query(BillPrediction).filter(BillPrediction.id == prediction_id, BillPrediction.user_id == current_user.id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction record not found.")

    filename = f"BhumiVolt_Report_User_{current_user.id}_{prediction_id}.pdf"
    report_path = os.path.join(settings.REPORT_DIR, filename)
    
    if not os.path.exists(report_path):
        # Generate on the fly if not generated yet
        # Fetch corresponding source info
        bill_info = {}
        if pred.source_type == "manual":
            source = db.query(ManualBillEntry).filter(ManualBillEntry.id == pred.source_id).first()
            if source:
                bill_info = {
                    "billing_month": "Current Month",
                    "current_bill": source.current_bill,
                    "units_consumed": source.monthly_units,
                    "state": source.state
                }
        else:
            source = db.query(BillUpload).filter(BillUpload.id == pred.source_id).first()
            if source:
                bill_info = {
                    "billing_month": source.billing_month,
                    "current_bill": source.bill_amount,
                    "units_consumed": source.units_consumed,
                    "state": "N/A"
                }
        generate_bill_pdf(pred, current_user.email, report_path, bill_info)

    return FileResponse(report_path, media_type="application/pdf", filename=filename)
