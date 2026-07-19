import os
import joblib
import pandas as pd
import numpy as np
from loguru import logger
from typing import Dict, Any, List, Tuple
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from backend.core.config import settings
from backend.services.data_pipeline import run_pipeline

MODEL_FILE = os.path.join(settings.MODEL_DIR, "anomaly_detector.joblib")
SCALER_FILE = os.path.join(settings.MODEL_DIR, "anomaly_scaler.joblib")

def train_anomaly_detector(
    df: pd.DataFrame, 
    contamination: float = 0.01
) -> Tuple[IsolationForest, StandardScaler, pd.DataFrame, Dict[str, Any]]:
    """Trains an Isolation Forest anomaly detector on energy consumption and weather parameters."""
    logger.info("Training Isolation Forest Anomaly Detector...")
    
    # Feature columns for anomaly detection
    features = [
        'energy_sum', 'energy_sum_rolling_mean_7', 'energy_sum_rolling_std_7', 
        'temperatureMax', 'humidity', 'Weekend_Flag', 'Holiday_Flag'
    ]
    
    X = df[features].copy()
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Fit Isolation Forest
    model = IsolationForest(
        n_estimators=100, 
        contamination=contamination, 
        random_state=42, 
        n_jobs=-1
    )
    model.fit(X_scaled)
    
    # Serialize model and scaler
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    joblib.dump(scaler, SCALER_FILE)
    logger.info(f"Saved anomaly detector model to {MODEL_FILE}")
    
    # Add anomaly indicators and scores to training dataframe
    df['anomaly_indicator'] = model.predict(X_scaled)  # -1 = anomaly, 1 = normal
    df['anomaly_score'] = model.decision_function(X_scaled)  # negative = more anomalous
    
    # Calculate training stats
    anomalies_found = int((df['anomaly_indicator'] == -1).sum())
    
    metrics = {
        "contamination": contamination,
        "anomalies_detected": anomalies_found,
        "mean_anomaly_score": float(df['anomaly_score'].mean())
    }
    
    return model, scaler, df, metrics

def load_anomaly_model() -> Tuple[IsolationForest, StandardScaler]:
    """Loads existing anomaly detector from models/."""
    if not (os.path.exists(MODEL_FILE) and os.path.exists(SCALER_FILE)):
        raise FileNotFoundError("Anomaly model or scaler files not found. Train first.")
    
    model = joblib.load(MODEL_FILE)
    scaler = joblib.load(SCALER_FILE)
    return model, scaler

def map_score_to_severity(score: float) -> str:
    """Classifies anomalous scores into low, medium, or high severity categories."""
    if score >= 0.0:
        return "Normal"
    elif score < 0.0 and score >= -0.05:
        return "Low"
    elif score < -0.05 and score >= -0.12:
        return "Medium"
    else:
        return "High"

def detect_anomalies(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Runs anomaly predictions on given input data and extracts detailed severity logs."""
    logger.info("Running anomaly detection on input dataset...")
    
    features = [
        'energy_sum', 'energy_sum_rolling_mean_7', 'energy_sum_rolling_std_7', 
        'temperatureMax', 'humidity', 'Weekend_Flag', 'Holiday_Flag'
    ]
    
    X = df[features].copy()
    
    # Load model and scaler
    try:
        model, scaler = load_anomaly_model()
    except FileNotFoundError:
        logger.warning("Anomaly model not found, training one dynamically on input dataset.")
        model, scaler, _, _ = train_anomaly_detector(df)
        
    X_scaled = scaler.transform(X)
    
    # Predict
    indicators = model.predict(X_scaled)
    scores = model.decision_function(X_scaled)
    
    df_results = df.copy()
    df_results['anomaly_indicator'] = indicators
    df_results['anomaly_score'] = scores
    
    # Filter anomalies
    anomalies = df_results[df_results['anomaly_indicator'] == -1]
    
    anomaly_list = []
    for _, row in anomalies.iterrows():
        score = float(row['anomaly_score'])
        severity = map_score_to_severity(score)
        
        anomaly_list.append({
            "timestamp": row['day'].strftime('%Y-%m-%d'),
            "household": row['LCLid'],
            "score": score,
            "severity": severity,
            "actual_value": float(row['energy_sum']),
            "expected_value": float(row['energy_sum_rolling_mean_7'])
        })
        
    logger.info(f"Anomaly detection complete. Found {len(anomaly_list)} anomaly incidents.")
    return anomaly_list

def run_anomaly_pipeline(limit: int = None) -> List[Dict[str, Any]]:
    """Runs pipeline and detects anomalies."""
    engineered_df, _ = run_pipeline(limit=limit)
    
    # Train or detect
    if not (os.path.exists(MODEL_FILE) and os.path.exists(SCALER_FILE)):
        logger.info("Training Isolation Forest on initial execution...")
        train_anomaly_detector(engineered_df)
        
    return detect_anomalies(engineered_df)
