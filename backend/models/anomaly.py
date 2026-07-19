from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, DateTime, Boolean, func
from sqlalchemy.orm import relationship
from backend.database.session import Base

class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True)
    household_id = Column(Integer, ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True)
    anomaly_date = Column(Date, index=True, nullable=False)
    actual_value = Column(Float, nullable=False)
    expected_value = Column(Float, nullable=False)
    severity = Column(String(50), default="Low", nullable=False)  # Low, Medium, High
    description = Column(String(500), nullable=True)
    is_resolved = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    household = relationship("Household", back_populates="anomalies")
