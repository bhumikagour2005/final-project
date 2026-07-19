from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from backend.database.session import Base

class Household(Base):
    __tablename__ = "households"

    id = Column(Integer, primary_key=True, index=True)
    LCLid = Column(String(50), unique=True, index=True, nullable=False)
    stdorToU = Column(String(50), nullable=True)
    Acorn = Column(String(50), nullable=True)
    Acorn_grouped = Column(String(100), nullable=True)
    file = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    energy_consumption = relationship("EnergyConsumption", back_populates="household", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="household", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="household", cascade="all, delete-orphan")
    anomalies = relationship("Anomaly", back_populates="household", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="household", cascade="all, delete-orphan")
