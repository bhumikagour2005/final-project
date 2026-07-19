from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator
from backend.core.config import settings

from loguru import logger
import os

db_url = settings.DATABASE_URL
connect_args = {}

if "sqlite" not in db_url.lower():
    try:
        # Dry connection to check if Postgres is running
        temp_engine = create_engine(db_url, connect_args={"connect_timeout": 1})
        with temp_engine.connect() as conn:
            pass
        temp_engine.dispose()
        logger.info("Successfully connected to PostgreSQL database.")
    except Exception:
        logger.warning("PostgreSQL server is unreachable on localhost. Falling back to SQLite local database.")
        db_url = "sqlite:///energy_db.db"

if "sqlite" in db_url.lower():
    connect_args = {"check_same_thread": False}

# Create engine
engine = create_engine(
    db_url,
    pool_pre_ping=True,
    connect_args=connect_args
)

# Create session maker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declarative Base
Base = declarative_base()


# DB Dependency injection function for FastAPI endpoints
def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
