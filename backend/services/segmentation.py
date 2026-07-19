import os
import joblib
import pandas as pd
import numpy as np
from loguru import logger
from typing import Dict, Any, Tuple
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from backend.core.config import settings
from backend.services.data_pipeline import run_pipeline

MODEL_FILE = os.path.join(settings.MODEL_DIR, "kmeans_model.joblib")
SCALER_FILE = os.path.join(settings.MODEL_DIR, "kmeans_scaler.joblib")

def build_household_profiles(df: pd.DataFrame) -> pd.DataFrame:
    """Groups daily timeseries data by household LCLid to build static profiles for clustering."""
    logger.info("Building static household profiles for segmentation...")
    
    # Aggregate consumption stats
    agg_df = df.groupby('LCLid').agg(
        mean_consumption=('energy_sum', 'mean'),
        max_consumption=('energy_sum', 'max'),
        min_consumption=('energy_sum', 'min'),
        std_consumption=('energy_sum', 'std'),
        total_days=('energy_sum', 'count'),
        tariff=('Tariff_Encoded', 'first'),
        acorn_group=('Acorn_Group_Encoded', 'first')
    ).reset_index()
    
    # Handle NaNs in std
    agg_df['std_consumption'] = agg_df['std_consumption'].fillna(0)
    
    # Feature 1: Peakiness Ratio (Max/Mean)
    agg_df['peak_ratio'] = agg_df['max_consumption'] / (agg_df['mean_consumption'] + 0.001)
    
    # Feature 2: Weekend vs Weekday usage ratio
    weekend_means = df[df['Weekend_Flag'] == 1].groupby('LCLid')['energy_sum'].mean()
    weekday_means = df[df['Weekend_Flag'] == 0].groupby('LCLid')['energy_sum'].mean()
    
    agg_df['weekend_mean_ratio'] = agg_df['LCLid'].map(weekend_means) / (agg_df['LCLid'].map(weekday_means) + 0.001)
    agg_df['weekend_mean_ratio'] = agg_df['weekend_mean_ratio'].fillna(1.0)
    
    # Feature 3: Winter vs Summer usage ratio
    winter_means = df[df['Season'] == 1].groupby('LCLid')['energy_sum'].mean()
    summer_means = df[df['Season'] == 3].groupby('LCLid')['energy_sum'].mean()
    
    agg_df['winter_summer_ratio'] = agg_df['LCLid'].map(winter_means) / (agg_df['LCLid'].map(summer_means) + 0.001)
    agg_df['winter_summer_ratio'] = agg_df['winter_summer_ratio'].fillna(1.0)
    
    # Replace infinite values with default threshold limits
    agg_df = agg_df.replace([np.inf, -np.inf], 1.0)
    return agg_df

def train_segmentation(
    profiles: pd.DataFrame, 
    n_clusters: int = 4
) -> Tuple[KMeans, StandardScaler, pd.DataFrame, Dict[str, Any]]:
    """Trains a KMeans model on scaled household profile parameters and returns cluster metrics."""
    logger.info(f"Training KMeans model with n_clusters={n_clusters}...")
    
    # Select feature columns for clustering
    features = [
        'mean_consumption', 'max_consumption', 'std_consumption', 
        'peak_ratio', 'weekend_mean_ratio', 'winter_summer_ratio', 
        'tariff', 'acorn_group'
    ]
    
    X = profiles[features].copy()
    
    # Scaling
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Fit KMeans
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    profiles['cluster'] = kmeans.fit_predict(X_scaled)
    
    # Serialize model and scaler
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    joblib.dump(kmeans, MODEL_FILE)
    joblib.dump(scaler, SCALER_FILE)
    logger.info(f"Saved KMeans model to {MODEL_FILE}")
    
    # Generate cluster profiles summaries
    summaries = {}
    cluster_centers = scaler.inverse_transform(kmeans.cluster_centers_)
    
    for cluster_id in range(n_clusters):
        c_profiles = profiles[profiles['cluster'] == cluster_id]
        
        # Human readable names / descriptions for profiles based on mean consumption
        mean_usage = c_profiles['mean_consumption'].mean()
        peakiness = c_profiles['peak_ratio'].mean()
        size = len(c_profiles)
        
        summaries[f"Cluster {cluster_id}"] = {
            "size": size,
            "pct_of_total": f"{(size / len(profiles)) * 100:.1f}%",
            "avg_daily_consumption_kwh": float(mean_usage),
            "avg_peak_ratio": float(peakiness),
            "description": determine_cluster_label(mean_usage, peakiness)
        }
        
    metrics = {
        "inertia": float(kmeans.inertia_),
        "cluster_summaries": summaries
    }
    
    return kmeans, scaler, profiles, metrics

def determine_cluster_label(mean_usage: float, peakiness: float) -> str:
    """Rules to output human readable profile classifications."""
    if mean_usage < 6.0:
        return "Eco-Conservers (Low consumption, flat load)"
    elif mean_usage > 18.0:
        return "Heavy Load Users (Very high consumption, high base rate)"
    elif peakiness > 2.5:
        return "Peak Spikers (Standard usage with intense demand peaks)"
    else:
        return "Standard Households (Average consumption, consistent timeseries profile)"

def load_segmentation_model() -> Tuple[KMeans, StandardScaler]:
    """Loads existing models from disk without retraining."""
    if not (os.path.exists(MODEL_FILE) and os.path.exists(SCALER_FILE)):
        raise FileNotFoundError("Clustering model or scaler not found. Train first.")
    
    kmeans = joblib.load(MODEL_FILE)
    scaler = joblib.load(SCALER_FILE)
    return kmeans, scaler

def run_segmentation(limit_households: int = None) -> Dict[str, Any]:
    """
    Executes full segmentation flow.
    Returns details on household groupings.
    """
    # 1. Run pipeline (limit for testing)
    engineered_df, _ = run_pipeline(limit=limit_households * 365 if limit_households else None)
    
    # 2. Build Profiles
    profiles = build_household_profiles(engineered_df)
    
    # 3. Train or Load Model
    if os.path.exists(MODEL_FILE) and os.path.exists(SCALER_FILE):
        logger.info("Loading existing KMeans model from disk...")
        kmeans, scaler = load_segmentation_model()
        features = [
            'mean_consumption', 'max_consumption', 'std_consumption', 
            'peak_ratio', 'weekend_mean_ratio', 'winter_summer_ratio', 
            'tariff', 'acorn_group'
        ]
        X_scaled = scaler.transform(profiles[features])
        profiles['cluster'] = kmeans.predict(X_scaled)
        
        # Calculate inertia
        inertia = float(kmeans.score(X_scaled) * -1)
        
        # Re-build cluster summaries
        summaries = {}
        for cluster_id in range(kmeans.n_clusters):
            c_profiles = profiles[profiles['cluster'] == cluster_id]
            mean_usage = c_profiles['mean_consumption'].mean() if len(c_profiles) > 0 else 0
            peakiness = c_profiles['peak_ratio'].mean() if len(c_profiles) > 0 else 1
            summaries[f"Cluster {cluster_id}"] = {
                "size": len(c_profiles),
                "pct_of_total": f"{(len(c_profiles) / len(profiles)) * 100:.1f}%",
                "avg_daily_consumption_kwh": float(mean_usage),
                "avg_peak_ratio": float(peakiness),
                "description": determine_cluster_label(mean_usage, peakiness)
            }
        metrics = {
            "inertia": inertia,
            "cluster_summaries": summaries
        }
    else:
        kmeans, scaler, profiles, metrics = train_segmentation(profiles)
        
    # Return brief profile lists mapping household to cluster ID
    mapping = dict(zip(profiles['LCLid'], profiles['cluster'].astype(int)))
    metrics["household_mappings"] = mapping
    
    return metrics
