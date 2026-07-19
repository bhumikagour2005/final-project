import io
import os
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import text
from loguru import logger
from datetime import datetime

from backend.core.config import settings
from backend.database.session import engine, SessionLocal
from backend.models.household import Household
from backend.models.weather import WeatherDaily, WeatherHourly
from backend.models.energy import EnergyConsumption

def load_households_df() -> pd.DataFrame:
    filepath = os.path.join(settings.DATASET_DIR, "informations_households.csv")
    logger.info(f"Loading households from {filepath}")
    return pd.read_csv(filepath)

def load_weather_daily_df() -> pd.DataFrame:
    filepath = os.path.join(settings.DATASET_DIR, "weather_daily_darksky.csv")
    logger.info(f"Loading daily weather from {filepath}")
    df = pd.read_csv(filepath)
    df['time'] = pd.to_datetime(df['time'])
    return df

def load_weather_hourly_df() -> pd.DataFrame:
    filepath = os.path.join(settings.DATASET_DIR, "weather_hourly_darksky.csv")
    logger.info(f"Loading hourly weather from {filepath}")
    df = pd.read_csv(filepath)
    df['time'] = pd.to_datetime(df['time'])
    return df

def load_bank_holidays() -> set:
    filepath = os.path.join(settings.DATASET_DIR, "uk_bank_holidays.csv")
    logger.info(f"Loading bank holidays from {filepath}")
    df = pd.read_csv(filepath)
    # Parse dates
    holiday_dates = pd.to_datetime(df['Bank holidays']).dt.date.tolist()
    return set(holiday_dates)

def seed_households():
    logger.info("Seeding households table...")
    df = load_households_df()
    
    db = SessionLocal()
    try:
        # Check if already seeded
        existing_count = db.query(Household).count()
        if existing_count > 0:
            logger.info(f"Households table already contains {existing_count} records. Skipping.")
            return

        # Prepare records
        records = df.to_dict(orient="records")
        db.bulk_insert_mappings(Household, records)
        db.commit()
        logger.info(f"Successfully seeded {len(records)} households!")
    except Exception as e:
        db.rollback()
        logger.error(f"Error seeding households: {str(e)}")
        raise e
    finally:
        db.close()

def seed_weather():
    logger.info("Seeding weather tables...")
    db = SessionLocal()
    try:
        # 1. Seed Daily Weather
        existing_daily = db.query(WeatherDaily).count()
        if existing_daily == 0:
            df_daily = load_weather_daily_df()
            daily_cols = [
                'time', 'temperatureMax', 'temperatureMin', 'apparentTemperatureMax', 
                'apparentTemperatureMin', 'humidity', 'windSpeed', 'pressure', 
                'cloudCover', 'summary', 'dewPoint', 'visibility', 'uvIndex', 'moonPhase'
            ]
            # Ensure columns exist in DataFrame before selecting
            cols_to_use = [col for col in daily_cols if col in df_daily.columns]
            df_to_insert = df_daily[cols_to_use].copy()
            # Replace NaNs with None for SQL insertion
            df_to_insert = df_to_insert.replace({np.nan: None})
            
            records = df_to_insert.to_dict(orient="records")
            db.bulk_insert_mappings(WeatherDaily, records)
            db.commit()
            logger.info(f"Successfully seeded {len(records)} daily weather records!")
        else:
            logger.info(f"WeatherDaily already contains {existing_daily} records. Skipping daily.")

        # 2. Seed Hourly Weather
        existing_hourly = db.query(WeatherHourly).count()
        if existing_hourly == 0:
            df_hourly = load_weather_hourly_df()
            hourly_cols = [
                'time', 'temperature', 'apparentTemperature', 'humidity', 
                'windSpeed', 'pressure', 'summary', 'dewPoint', 'visibility'
            ]
            cols_to_use = [col for col in hourly_cols if col in df_hourly.columns]
            df_to_insert = df_hourly[cols_to_use].copy()
            df_to_insert = df_to_insert.replace({np.nan: None})
            
            records = df_to_insert.to_dict(orient="records")
            db.bulk_insert_mappings(WeatherHourly, records)
            db.commit()
            logger.info(f"Successfully seeded {len(records)} hourly weather records!")
        else:
            logger.info(f"WeatherHourly already contains {existing_hourly} records. Skipping hourly.")

    except Exception as e:
        db.rollback()
        logger.error(f"Error seeding weather: {str(e)}")
        raise e
    finally:
        db.close()

def preprocess_energy_data(limit: int = None) -> pd.DataFrame:
    """
    Loads, cleans, and performs feature engineering on energy dataset.
    """
    daily_filepath = os.path.join(settings.DATASET_DIR, "daily_dataset.csv")
    logger.info(f"Preprocessing energy consumption from {daily_filepath}")
    
    # Load dataset with custom nrows if limit set (useful for quick local tests)
    if limit:
        df = pd.read_csv(daily_filepath, nrows=limit)
    else:
        df = pd.read_csv(daily_filepath)
        
    # Drop rows without primary target
    df = df.dropna(subset=['energy_sum'])
    
    # Remove duplicates
    df = df.drop_duplicates(subset=['LCLid', 'day'])
    
    # Parse date
    df['day'] = pd.to_datetime(df['day'])
    
    # Handle outlier energy values: Cap at 99.9th percentile to exclude extreme erroneous inputs
    cap_val = df['energy_sum'].quantile(0.999)
    logger.info(f"Capping energy_sum outliers above {cap_val:.2f} kWh")
    df['energy_sum'] = df['energy_sum'].clip(upper=cap_val)
    
    # Sort for rolling and lag calculations
    df = df.sort_values(by=['LCLid', 'day'])
    
    # Lag features (previous day, same day last week)
    logger.info("Generating lag features...")
    df['energy_sum_lag_1'] = df.groupby('LCLid')['energy_sum'].shift(1)
    df['energy_sum_lag_7'] = df.groupby('LCLid')['energy_sum'].shift(7)
    
    # Rolling averages (7-day rolling mean, shifted by 1 to prevent data leakage)
    logger.info("Generating rolling mean features...")
    df['energy_sum_rolling_mean_7'] = (
        df.groupby('LCLid')['energy_sum']
        .shift(1)
        .rolling(window=7, min_periods=1)
        .mean()
    )
    
    # Date/Time features
    logger.info("Generating datetime and seasonal features...")
    df['Year'] = df['day'].dt.year
    df['Month'] = df['day'].dt.month
    df['Week'] = df['day'].dt.isocalendar().week.astype(int)
    df['Weekday'] = df['day'].dt.weekday
    df['Weekend'] = (df['day'].dt.weekday >= 5).astype(int)
    # Season mapper: 1=Winter, 2=Spring, 3=Summer, 4=Autumn
    df['Season'] = df['day'].dt.month.map({
        12: 1, 1: 1, 2: 1,
        3: 2, 4: 2, 5: 2,
        6: 3, 7: 3, 8: 3,
        9: 4, 10: 4, 11: 4
    })
    
    # Holiday flags
    holidays = load_bank_holidays()
    df['Holiday_Flag'] = df['day'].dt.date.isin(holidays).astype(int)
    
    # Handle remaining nulls in lag/rolling features by forward filling then filling with overall mean
    df['energy_sum_lag_1'] = df.groupby('LCLid')['energy_sum_lag_1'].ffill().fillna(df['energy_sum'].mean())
    df['energy_sum_lag_7'] = df.groupby('LCLid')['energy_sum_lag_7'].ffill().fillna(df['energy_sum'].mean())
    df['energy_sum_rolling_mean_7'] = df.groupby('LCLid')['energy_sum_rolling_mean_7'].ffill().fillna(df['energy_sum'].mean())
    
    logger.info("Data preprocessing completed successfully.")
    return df

def seed_energy_consumption(limit: int = None):
    logger.info("Seeding energy_consumption table...")
    db = SessionLocal()
    
    try:
        # Check if already seeded
        existing_count = db.query(EnergyConsumption).count()
        if existing_count > 0 and limit is None:
            logger.info(f"EnergyConsumption table already contains {existing_count} records. Skipping.")
            return

        # Step 1: Preprocess DataFrame
        df = preprocess_energy_data(limit=limit)
        
        # Step 2: Map LCLid to Household database ID to resolve foreign key
        logger.info("Mapping LCLid to Household IDs...")
        households = pd.read_sql(db.query(Household.id, Household.LCLid).statement, db.bind)
        h_map = dict(zip(households['LCLid'], households['id']))
        
        df['household_id'] = df['LCLid'].map(h_map)
        # Drop rows that don't match any active household in database
        df = df.dropna(subset=['household_id'])
        df['household_id'] = df['household_id'].astype(int)
        
        # Select target columns matching Database schema
        db_cols = [
            'household_id', 'LCLid', 'day', 'energy_median', 'energy_mean', 
            'energy_max', 'energy_count', 'energy_std', 'energy_sum', 'energy_min'
        ]
        df_db = df[db_cols].copy()
        
        # Step 3: Run High Performance bulk COPY if using PostgreSQL, fallback to standard bulk insert
        logger.info("Inserting records into the database...")
        db_url = settings.DATABASE_URL
        
        if "postgresql" in db_url:
            logger.info("Using PostgreSQL Bulk COPY execution...")
            conn = engine.raw_connection()
            cursor = conn.cursor()
            
            # Write to StringIO buffer in tab-separated format
            output = io.StringIO()
            # Date needs to be string formatted for COPY
            df_db['day'] = df_db['day'].dt.strftime('%Y-%m-%d')
            df_db = df_db.replace({np.nan: None})
            
            # Format row strings
            df_db.to_csv(output, sep='\t', header=False, index=False)
            output.seek(0)
            
            # Execute COPY
            cursor.copy_expert(
                f"COPY energy_consumption ({', '.join(db_cols)}) FROM STDIN WITH NULL AS ''", 
                output
            )
            conn.commit()
            cursor.close()
            conn.close()
            logger.info(f"Successfully copy-loaded {len(df_db)} energy consumption records!")
        else:
            # Fallback for SQLite testing / development
            logger.info("Using standard SQLAlchemy bulk insert mappings (SQLite fallback)...")
            # Replace NaNs for SQL
            df_db = df_db.replace({np.nan: None})
            # Convert timestamp to date
            df_db['day'] = df_db['day'].dt.date
            records = df_db.to_dict(orient="records")
            db.bulk_insert_mappings(EnergyConsumption, records)
            db.commit()
            logger.info(f"Successfully bulk-inserted {len(records)} energy consumption records!")
            
    except Exception as e:
        db.rollback()
        logger.error(f"Error seeding energy consumption: {str(e)}")
        raise e
    finally:
        db.close()

def run_etl_pipeline(limit: int = None):
    logger.info("Starting Full Platform ETL pipeline...")
    start_time = datetime.now()
    
    # 1. Households
    seed_households()
    
    # 2. Weather
    seed_weather()
    
    # 3. Energy Consumption
    seed_energy_consumption(limit=limit)
    
    duration = datetime.now() - start_time
    logger.info(f"Full ETL Pipeline completed successfully in {duration.total_seconds():.2f}s!")
