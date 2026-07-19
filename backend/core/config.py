import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App Config
    APP_NAME: str = "BhumiVolt AI – Intelligent Energy Analytics & Smart Bill Prediction Platform"
    APP_ENV: str = "development"
    API_V1_STR: str = "/api/v1"
    
    # Security & Authentication
    SECRET_KEY: str = "9a7c3dbbcfd25d6fbfe4c9213be7833075c3ef27c3bd2946c59b20bdae0f0cd7"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALGORITHM: str = "HS256"
    
    # PostgreSQL Configuration
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "energy_db"
    POSTGRES_PORT: str = "5432"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/energy_db"
    
    # Storage & Workspace Paths
    DATASET_DIR: str = "data"
    MODEL_DIR: str = "models"
    REPORT_DIR: str = "reports"
    LOGS_DIR: str = "logs"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

settings = Settings()
