from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Boolean, func
from sqlalchemy.orm import relationship
from backend.database.session import Base

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    household_id = Column(Integer, ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(100), nullable=False)  # Behavior, Appliance, Tariff, PeakShifting
    recommendation_text = Column(String(1000), nullable=False)
    potential_savings = Column(Float, default=0.0, nullable=False)  # Currency savings (e.g., £/year)
    carbon_reduction = Column(Float, default=0.0, nullable=False)  # kgCO2 savings
    is_implemented = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    household = relationship("Household", back_populates="recommendations")
