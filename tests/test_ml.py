import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest

from backend.services.data_pipeline import engineer_features, generate_eda_report
from backend.services.segmentation import build_household_profiles, train_segmentation
from backend.services.anomalies import train_anomaly_detector, map_score_to_severity
from backend.services.forecasting import calculate_metrics

@pytest.fixture
def sample_timeseries_df():
    """Generates synthetic preprocessed dataframe for unit testing ML formulas."""
    # Generate 50 days of timeseries data for 2 distinct households (100 rows total)
    dates = [datetime(2012, 1, 1) + timedelta(days=i) for i in range(50)] * 2
    np.random.seed(42)
    energy = [10.0 + 3.0 * np.sin(i / 5.0) + np.random.normal(0, 0.5) for i in range(100)]
    lclids = ["MAC000131"] * 50 + ["MAC000132"] * 50
    
    df = pd.DataFrame({
        "LCLid": lclids,
        "day": dates,
        "energy_sum": energy,
        "stdorToU": ["ToU"] * 100,
        "Acorn_grouped": ["Wealthy"] * 100,
        "temperatureMax": [12.0 + 2.0 * np.cos(i / 10.0) for i in range(100)],
        "humidity": [0.75] * 100,
        "windSpeed": [5.0] * 100,
        "pressure": [1013.0] * 100,
        "cloudCover": [0.5] * 100,
        "summary": ["Partly Cloudy"] * 100,
        "dewPoint": [8.0] * 100,
        "visibility": [10.0] * 100,
        "Holiday_Flag": [0] * 100
    })
    return df

def test_feature_engineering_success(sample_timeseries_df):
    df_eng = engineer_features(sample_timeseries_df)
    
    assert "Year" in df_eng.columns
    assert "Month" in df_eng.columns
    assert "Weekend_Flag" in df_eng.columns
    assert "energy_sum_lag_1" in df_eng.columns
    assert "energy_sum_rolling_mean_7" in df_eng.columns
    assert "Tariff_Encoded" in df_eng.columns
    assert "Acorn_Group_Encoded" in df_eng.columns
    
    # Confirm lags and rolling has no nulls
    assert df_eng["energy_sum_lag_1"].isnull().sum() == 0
    assert df_eng["energy_sum_rolling_mean_7"].isnull().sum() == 0

def test_generate_eda_report_success(sample_timeseries_df):
    df_eng = engineer_features(sample_timeseries_df)
    report = generate_eda_report(df_eng)
    
    assert "summary_statistics" in report
    assert "correlation_matrix" in report
    assert "consumption_trends" in report
    assert "holiday_relationships" in report

def test_kmeans_segmentation_train_success(sample_timeseries_df):
    df_eng = engineer_features(sample_timeseries_df)
    profiles = build_household_profiles(df_eng)
    
    assert "mean_consumption" in profiles.columns
    assert "peak_ratio" in profiles.columns
    
    kmeans, scaler, profiles_res, metrics = train_segmentation(profiles, n_clusters=2)
    assert isinstance(kmeans, KMeans)
    assert "cluster" in profiles_res.columns
    assert "inertia" in metrics
    assert "Cluster 0" in metrics["cluster_summaries"]

def test_isolation_forest_anomaly_detection_train_success(sample_timeseries_df):
    df_eng = engineer_features(sample_timeseries_df)
    model, scaler, df_res, metrics = train_anomaly_detector(df_eng, contamination=0.05)
    
    assert isinstance(model, IsolationForest)
    assert "anomaly_indicator" in df_res.columns
    assert "anomaly_score" in df_res.columns
    assert metrics["anomalies_detected"] > 0
    
    # Test severity mappers
    assert map_score_to_severity(0.05) == "Normal"
    assert map_score_to_severity(-0.02) == "Low"
    assert map_score_to_severity(-0.08) == "Medium"
    assert map_score_to_severity(-0.15) == "High"

def test_forecasting_evaluation_metrics():
    y_true = np.array([10.0, 12.0, 15.0, 11.0])
    y_pred = np.array([9.5, 12.5, 14.0, 11.2])
    
    metrics = calculate_metrics(y_true, y_pred)
    assert metrics["mae"] > 0
    assert metrics["rmse"] > 0
    assert metrics["r2"] > 0.80
    assert metrics["mape"] > 0.0
