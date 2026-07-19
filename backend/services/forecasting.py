import os
import json
import joblib
import pandas as pd
import numpy as np
from loguru import logger
from typing import Dict, Any, Tuple
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from prophet import Prophet
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from backend.core.config import settings
from backend.services.data_pipeline import run_pipeline

METADATA_FILE = os.path.join(settings.MODEL_DIR, "forecaster_metadata.json")

def calculate_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Calculates MAE, RMSE, R2, and MAPE metrics for model evaluations."""
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    # Prevent divide by zero in MAPE
    mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100
    
    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "mape": float(mape)
    }

def train_prophet(df_train: pd.DataFrame, df_test: pd.DataFrame) -> Tuple[Prophet, Dict[str, float], pd.DataFrame]:
    """Trains a Prophet timeseries model and predicts values on the validation test set."""
    logger.info("Training Prophet Timeseries Model...")
    
    # Prophet requires 'ds' and 'y' columns
    prophet_train = df_train[['day', 'energy_sum']].rename(columns={'day': 'ds', 'energy_sum': 'y'})
    
    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False
    )
    model.fit(prophet_train)
    
    # Forecast on test dates
    prophet_test = df_test[['day']].rename(columns={'day': 'ds'})
    forecast = model.predict(prophet_test)
    
    # Extract prediction
    y_pred = forecast['yhat'].values
    y_true = df_test['energy_sum'].values
    
    metrics = calculate_metrics(y_true, y_pred)
    logger.info(f"Prophet metrics calculated: {metrics}")
    
    return model, metrics, forecast

def train_regressor_models(
    df_train: pd.DataFrame, 
    df_test: pd.DataFrame
) -> Tuple[RandomForestRegressor, XGBRegressor, Dict[str, Any], Dict[str, Any]]:
    """Trains Random Forest and XGBoost models on engineered dataset features."""
    logger.info("Training supervised regression forecasters (Random Forest & XGBoost)...")
    
    features = [
        'Year', 'Month', 'Quarter', 'Week', 'Day', 'Weekday', 'Weekend_Flag', 'Season', 
        'Holiday_Flag', 'temperatureMax', 'humidity', 'windSpeed', 'pressure', 
        'Tariff_Encoded', 'Acorn_Group_Encoded', 'energy_sum_lag_1', 'energy_sum_lag_7', 
        'energy_sum_rolling_mean_7', 'energy_sum_rolling_std_7', 'energy_sum_moving_avg_14'
    ]
    
    X_train = df_train[features].copy()
    y_train = df_train['energy_sum'].values
    
    X_test = df_test[features].copy()
    y_test = df_test['energy_sum'].values
    
    # 1. Random Forest Regressor
    logger.info("Fitting Random Forest Regressor...")
    rf = RandomForestRegressor(n_estimators=50, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    rf_preds = rf.predict(X_test)
    rf_metrics = calculate_metrics(y_test, rf_preds)
    logger.info(f"Random Forest metrics: {rf_metrics}")
    
    # 2. XGBoost Regressor
    logger.info("Fitting XGBoost Regressor...")
    xgb = XGBRegressor(n_estimators=50, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
    xgb.fit(X_train, y_train)
    xgb_preds = xgb.predict(X_test)
    xgb_metrics = calculate_metrics(y_test, xgb_preds)
    logger.info(f"XGBoost metrics: {xgb_metrics}")
    
    return rf, xgb, rf_metrics, xgb_metrics

def save_forecaster_artifacts(
    prophet_model: Prophet,
    rf_model: RandomForestRegressor,
    xgb_model: XGBRegressor,
    all_metrics: Dict[str, Any],
    champion_name: str
):
    """Saves model binaries to models/ directory and logs metrics metadata."""
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    
    # Save binaries
    joblib.dump(rf_model, os.path.join(settings.MODEL_DIR, "forecaster_rf.joblib"))
    joblib.dump(xgb_model, os.path.join(settings.MODEL_DIR, "forecaster_xgb.joblib"))
    joblib.dump(prophet_model, os.path.join(settings.MODEL_DIR, "forecaster_prophet.joblib"))
    
    # Write metadata
    metadata = {
        "champion": champion_name,
        "metrics": all_metrics,
        "features_used": [
            'Year', 'Month', 'Quarter', 'Week', 'Day', 'Weekday', 'Weekend_Flag', 'Season', 
            'Holiday_Flag', 'temperatureMax', 'humidity', 'windSpeed', 'pressure', 
            'Tariff_Encoded', 'Acorn_Group_Encoded', 'energy_sum_lag_1', 'energy_sum_lag_7', 
            'energy_sum_rolling_mean_7', 'energy_sum_rolling_std_7', 'energy_sum_moving_avg_14'
        ]
    }
    
    with open(METADATA_FILE, "w") as f:
        json.dump(metadata, f, indent=4)
        
    logger.info(f"Saved forecaster metadata and models. Champion: {champion_name}")

def load_forecaster_model(model_type: str = "prophet") -> Any:
    """Loads a serialized forecasting model from models/ directory."""
    path = os.path.join(settings.MODEL_DIR, f"forecaster_{model_type}.joblib")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Model file '{path}' not found. Please train models first.")
    return joblib.load(path)

def make_future_forecast(horizon_days: int) -> pd.DataFrame:
    """
    Extrapolates future daily energy sum using the trained Prophet model,
    returning projections along with lower and upper confidence intervals.
    """
    logger.info(f"Generating Prophet forecast for future horizon: {horizon_days} days...")
    model = load_forecaster_model("prophet")
    
    future = model.make_future_dataframe(periods=horizon_days, freq='D')
    forecast = model.predict(future)
    
    # Filter only the future period
    future_forecast = forecast.tail(horizon_days)[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].copy()
    future_forecast = future_forecast.rename(columns={
        'ds': 'day',
        'yhat': 'predicted_value',
        'yhat_lower': 'confidence_lower',
        'yhat_upper': 'confidence_upper'
    })
    return future_forecast

def run_forecasting_pipeline(limit: int = None) -> Dict[str, Any]:
    """
    Executes full data extraction, splits dataset, trains RF/XGB/Prophet,
    evaluates validation metrics, registers champion, and saves artifacts.
    """
    # 1. Run pipeline to get dataset
    engineered_df, _ = run_pipeline(limit=limit)
    
    # 2. Chronological split (80% Train, 20% Test)
    split_idx = int(len(engineered_df) * 0.8)
    df_train = engineered_df.iloc[:split_idx].copy()
    df_test = engineered_df.iloc[split_idx:].copy()
    
    # 3. Train models
    prophet_model, prophet_metrics, _ = train_prophet(df_train, df_test)
    rf_model, xgb_model, rf_metrics, xgb_metrics = train_regressor_models(df_train, df_test)
    
    # 4. Compare performance & select champion based on RMSE
    all_metrics = {
        "prophet": prophet_metrics,
        "random_forest": rf_metrics,
        "xgboost": xgb_metrics
    }
    
    rmses = {
        "prophet": prophet_metrics["rmse"],
        "random_forest": rf_metrics["rmse"],
        "xgboost": xgb_metrics["rmse"]
    }
    
    champion_name = min(rmses, key=rmses.get)
    
    # 5. Save artifacts
    save_forecaster_artifacts(prophet_model, rf_model, xgb_model, all_metrics, champion_name)
    
    return {
        "champion": champion_name,
        "metrics": all_metrics
    }
