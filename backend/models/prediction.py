from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import relationship
from backend.database.session import Base

class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    household_id = Column(Integer, ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True)
    target_date = Column(Date, index=True, nullable=False)
    predicted_value = Column(Float, nullable=False)
    model_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("household_id", "target_date", "model_name", name="uq_household_prediction"),
    )

    # Relationships
    household = relationship("Household", back_populates="predictions")
