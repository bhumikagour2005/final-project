import os
import pandas as pd
import numpy as np
from loguru import logger
from typing import Dict, Any, Tuple
from sklearn.preprocessing import LabelEncoder, StandardScaler

from backend.core.config import settings

REQUIRED_FILES = [
    "daily_dataset.csv",
    "informations_households.csv",
    "weather_daily_darksky.csv",
    "weather_hourly_darksky.csv",
    "uk_bank_holidays.csv"
]

def validate_datasets_exist():
    """Validates that all required files exist in the dataset directory."""
    missing_files = []
    for filename in REQUIRED_FILES:
        filepath = os.path.join(settings.DATASET_DIR, filename)
        if not os.path.exists(filepath):
            missing_files.append(filename)
    
    if missing_files:
        err_msg = f"Missing required datasets in '{settings.DATASET_DIR}': {', '.join(missing_files)}"
        logger.error(err_msg)
        raise FileNotFoundError(err_msg)
    logger.info("All required dataset files validated and present.")

def load_raw_data(limit: int = None) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Loads all five datasets from the workspace."""
    validate_datasets_exist()
    
    households = pd.read_csv(os.path.join(settings.DATASET_DIR, "informations_households.csv"))
    weather_daily = pd.read_csv(os.path.join(settings.DATASET_DIR, "weather_daily_darksky.csv"))
    weather_hourly = pd.read_csv(os.path.join(settings.DATASET_DIR, "weather_hourly_darksky.csv"))
    holidays = pd.read_csv(os.path.join(settings.DATASET_DIR, "uk_bank_holidays.csv"))
    
    # Load energy daily consumption (potentially limited for tests)
    energy_path = os.path.join(settings.DATASET_DIR, "daily_dataset.csv")
    if limit:
        logger.info(f"Loading energy consumption dataset with limit of {limit} rows.")
        energy = pd.read_csv(energy_path, nrows=limit)
    else:
        logger.info("Loading full energy consumption dataset.")
        energy = pd.read_csv(energy_path)
        
    return energy, households, weather_daily, weather_hourly, holidays

def preprocess_and_merge(
    energy: pd.DataFrame, 
    households: pd.DataFrame, 
    weather_daily: pd.DataFrame, 
    holidays: pd.DataFrame
) -> pd.DataFrame:
    """Cleans, formats, and merges datasets."""
    logger.info("Running preprocessing pipeline...")
    
    # 1. Clean energy dataframe
    energy = energy.dropna(subset=['energy_sum'])
    energy = energy.drop_duplicates(subset=['LCLid', 'day'])
    energy['day'] = pd.to_datetime(energy['day'])
    
    # invalid record removal (e.g. negative energy)
    energy = energy[energy['energy_sum'] >= 0]
    
    # Outlier capping
    cap_val = energy['energy_sum'].quantile(0.999)
    energy['energy_sum'] = energy['energy_sum'].clip(upper=cap_val)
    
    # 2. Merge with households (Tariff and Acorn)
    logger.info("Merging households metadata...")
    merged = pd.merge(energy, households, on='LCLid', how='left')
    
    # 3. Clean and merge daily weather
    logger.info("Merging daily weather metadata...")
    weather_daily['time'] = pd.to_datetime(weather_daily['time']).dt.normalize()
    # Select important weather features
    weather_cols = [
        'time', 'temperatureMax', 'temperatureMin', 'apparentTemperatureMax', 
        'apparentTemperatureMin', 'humidity', 'windSpeed', 'pressure', 
        'cloudCover', 'summary', 'dewPoint', 'visibility'
    ]
    cols_to_use = [col for col in weather_cols if col in weather_daily.columns]
    weather_sub = weather_daily[cols_to_use].copy()
    weather_sub = weather_sub.drop_duplicates(subset=['time'])
    
    merged = pd.merge(merged, weather_sub, left_on='day', right_on='time', how='left')
    merged = merged.drop(columns=['time'])
    
    # 4. Fill missing weather data using interpolation or forward fill
    fill_cols = [c for c in cols_to_use if c != 'time' and c != 'summary']
    for col in fill_cols:
        if col in merged.columns:
            merged[col] = merged[col].interpolate(method='linear').ffill().bfill()
            
    # 5. Clean and merge bank holidays
    logger.info("Merging bank holiday flag...")
    holidays['Bank holidays'] = pd.to_datetime(holidays['Bank holidays']).dt.normalize()
    holiday_set = set(holidays['Bank holidays'].dt.date)
    merged['Holiday_Flag'] = merged['day'].dt.date.isin(holiday_set).astype(int)
    
    # Sort chronologically
    merged = merged.sort_values(by=['LCLid', 'day']).reset_index(drop=True)
    return merged

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Generates time, seasonal, weather, lags, and rolling statistical indicators."""
    logger.info("Running feature engineering pipeline...")
    
    # Date properties
    df['Year'] = df['day'].dt.year
    df['Month'] = df['day'].dt.month
    df['Quarter'] = df['day'].dt.quarter
    df['Week'] = df['day'].dt.isocalendar().week.astype(int)
    df['Day'] = df['day'].dt.day
    df['Weekday'] = df['day'].dt.weekday
    df['Weekend_Flag'] = (df['day'].dt.weekday >= 5).astype(int)
    
    # Seasonal (1=Winter, 2=Spring, 3=Summer, 4=Autumn)
    df['Season'] = df['day'].dt.month.map({
        12: 1, 1: 1, 2: 1,
        3: 2, 4: 2, 5: 2,
        6: 3, 7: 3, 8: 3,
        9: 4, 10: 4, 11: 4
    })
    
    # Rolling and Lag features grouped by Household ID
    logger.info("Calculating lags, rolling statistics, and moving averages...")
    df['energy_sum_lag_1'] = df.groupby('LCLid')['energy_sum'].shift(1)
    df['energy_sum_lag_7'] = df.groupby('LCLid')['energy_sum'].shift(7)
    
    # 7-day rolling statistics
    df['energy_sum_rolling_mean_7'] = (
        df.groupby('LCLid')['energy_sum']
        .shift(1)
        .rolling(window=7, min_periods=1)
        .mean()
    )
    df['energy_sum_rolling_std_7'] = (
        df.groupby('LCLid')['energy_sum']
        .shift(1)
        .rolling(window=7, min_periods=1)
        .std()
    )
    
    # 14-day moving average
    df['energy_sum_moving_avg_14'] = (
        df.groupby('LCLid')['energy_sum']
        .shift(1)
        .rolling(window=14, min_periods=1)
        .mean()
    )
    
    # Fill any NaNs created by shift/rolling
    overall_mean = df['energy_sum'].mean()
    overall_std = df['energy_sum'].std() if df['energy_sum'].std() > 0 else 0.01
    
    df['energy_sum_lag_1'] = df['energy_sum_lag_1'].fillna(overall_mean)
    df['energy_sum_lag_7'] = df['energy_sum_lag_7'].fillna(overall_mean)
    df['energy_sum_rolling_mean_7'] = df['energy_sum_rolling_mean_7'].fillna(overall_mean)
    df['energy_sum_rolling_std_7'] = df['energy_sum_rolling_std_7'].fillna(overall_std)
    df['energy_sum_moving_avg_14'] = df['energy_sum_moving_avg_14'].fillna(overall_mean)
    
    # Encode categories (Tariff and Acorn Group)
    logger.info("Encoding categorical features...")
    df['stdorToU'] = df['stdorToU'].fillna('Std')
    df['Acorn_grouped'] = df['Acorn_grouped'].fillna('Comfortably Off')
    
    # Standard labels mapping
    tariff_encoder = LabelEncoder()
    df['Tariff_Encoded'] = tariff_encoder.fit_transform(df['stdorToU'])
    
    acorn_encoder = LabelEncoder()
    df['Acorn_Group_Encoded'] = acorn_encoder.fit_transform(df['Acorn_grouped'])
    
    return df

def generate_eda_report(df: pd.DataFrame) -> Dict[str, Any]:
    """Generates an exploratory data analysis report mapping correlations and metrics."""
    logger.info("Generating EDA report...")
    report = {}
    
    # 1. Summary statistics
    stats_cols = ['energy_sum', 'temperatureMax', 'humidity', 'windSpeed', 'pressure']
    valid_stats_cols = [c for c in stats_cols if c in df.columns]
    report['summary_statistics'] = df[valid_stats_cols].describe().to_dict()
    
    # 2. Missing value details
    report['missing_values'] = df.isnull().sum().to_dict()
    
    # 3. Correlation Matrix
    corr_cols = [
        'energy_sum', 'temperatureMax', 'humidity', 'windSpeed', 'pressure', 
        'Weekend_Flag', 'Holiday_Flag', 'energy_sum_lag_1', 'energy_sum_rolling_mean_7'
    ]
    valid_corr_cols = [c for c in corr_cols if c in df.columns]
    report['correlation_matrix'] = df[valid_corr_cols].corr().to_dict()
    
    # 4. Consumption trends by Month
    monthly_trend = df.groupby('Month')['energy_sum'].mean().to_dict()
    report['consumption_trends'] = monthly_trend
    
    # 5. Weather relationship (e.g. energy by temperature bucket)
    if 'temperatureMax' in df.columns:
        df['temp_bucket'] = pd.cut(df['temperatureMax'], bins=[-10, 0, 10, 20, 30, 45])
        temp_rel = df.groupby('temp_bucket', observed=False)['energy_sum'].mean().to_dict()
        # Convert Interval keys to strings for JSON serializability
        temp_rel_str = {str(k): v for k, v in temp_rel.items()}
        report['weather_relationships'] = temp_rel_str
        df = df.drop(columns=['temp_bucket'])
        
    # 6. Holiday relationship
    holiday_rel = df.groupby('Holiday_Flag')['energy_sum'].mean().to_dict()
    report['holiday_relationships'] = holiday_rel
    
    # 7. Acorn Group relationship
    if 'Acorn_grouped' in df.columns:
        acorn_rel = df.groupby('Acorn_grouped')['energy_sum'].mean().to_dict()
        report['acorn_analysis'] = acorn_rel
        
    logger.info("EDA report completed.")
    return report

def run_pipeline(limit: int = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Runs full data extraction, preprocessing, feature engineering and EDA reporting."""
    # 1. Load data
    energy, households, weather_daily, weather_hourly, holidays = load_raw_data(limit=limit)
    
    # 2. Clean and Merge
    merged = preprocess_and_merge(energy, households, weather_daily, holidays)
    
    # 3. Feature engineering
    engineered = engineer_features(merged)
    
    # 4. EDA
    eda = generate_eda_report(engineered)
    
    return engineered, eda
