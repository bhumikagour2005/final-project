from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger
import shutil
import os

from backend.database.session import get_db, SessionLocal
from backend.services.etl import run_etl_pipeline
from backend.models.activity import ActivityLog
from backend.core.config import settings

router = APIRouter()

@router.post("/upload", status_code=status.HTTP_201_CREATED, summary="Upload a raw dataset file")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Uploads a raw CSV dataset file (e.g., daily_dataset.csv, weather_daily_darksky.csv)
    and saves it to the uploads/ directory.
    """
    os.makedirs(settings.DATASET_DIR, exist_ok=True)
    target_path = os.path.join(settings.DATASET_DIR, file.filename)
    
    logger.info(f"Uploading file: {file.filename} to {target_path}")
    
    try:
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Log action
        log = ActivityLog(
            action="FILE_UPLOAD",
            details=f"Uploaded file {file.filename} size {os.path.getsize(target_path)} bytes"
        )
        db.add(log)
        db.commit()
        
        return {
            "message": f"Successfully uploaded {file.filename}",
            "file_path": target_path
        }
    except Exception as e:
        logger.error(f"Failed to upload file {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )

def bg_preprocess_task(limit: int = None):
    """Background task to run the ETL pipeline."""
    logger.info("Triggering ETL pipeline in background...")
    try:
        run_etl_pipeline(limit=limit)
        # Log success
        with SessionLocal() as session:
            log = ActivityLog(
                action="PREPROCESS_SUCCESS",
                details=f"Preprocessing successfully completed. Limit used: {limit}"
            )
            session.add(log)
            session.commit()
    except Exception as e:
        logger.error(f"Background preprocessing failed: {str(e)}")
        with SessionLocal() as session:
            log = ActivityLog(
                action="PREPROCESS_FAILED",
                details=f"Preprocessing failed: {str(e)}"
            )
            session.add(log)
            session.commit()

@router.post("/preprocess", status_code=status.HTTP_202_ACCEPTED, summary="Trigger data preprocessing & seeding")
async def trigger_preprocessing(
    background_tasks: BackgroundTasks,
    limit: int = None,
    db: Session = Depends(get_db)
):
    """
    Trigger the preprocessing and data ingestion pipeline.
    Optionally pass a 'limit' parameter to run on a subset (e.g. for testing).
    Executes asynchronously in a background worker.
    """
    # Log triggering action
    log = ActivityLog(
        action="PREPROCESS_TRIGGERED",
        details=f"Preprocessing triggered by client. Limit: {limit}"
    )
    db.add(log)
    db.commit()
    
    # Run the ETL pipeline in background
    background_tasks.add_task(bg_preprocess_task, limit)
    
    return {
        "status": "processing",
        "message": "Energy data preprocessing and database seeding has been scheduled.",
        "limit": limit
    }
