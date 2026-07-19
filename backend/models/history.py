from sqlalchemy import Column, Integer, String, DateTime, JSON, func
from backend.database.session import Base

class ModelHistory(Base):
    __tablename__ = "model_history"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False, index=True)  # prophet_forecast, xgboost_anomaly, etc.
    training_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    metrics = Column(JSON, nullable=True)  # {"rmse": 0.24, "mae": 0.18, "r2": 0.85}
    parameters = Column(JSON, nullable=True)  # {"n_estimators": 100, "max_depth": 5}
    model_path = Column(String(500), nullable=False)
