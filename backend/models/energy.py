from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from backend.database.session import Base

class EnergyConsumption(Base):
    __tablename__ = "energy_consumption"

    id = Column(Integer, primary_key=True, index=True)
    household_id = Column(Integer, ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True)
    LCLid = Column(String(50), index=True, nullable=False)
    day = Column(Date, index=True, nullable=False)
    energy_median = Column(Float, nullable=True)
    energy_mean = Column(Float, nullable=True)
    energy_max = Column(Float, nullable=True)
    energy_count = Column(Integer, nullable=True)
    energy_std = Column(Float, nullable=True)
    energy_sum = Column(Float, nullable=False, index=True)  # Primary Target Column
    energy_min = Column(Float, nullable=True)

    # Unique Constraint to prevent duplicate daily records for the same household
    __table_args__ = (
        UniqueConstraint("household_id", "day", name="uq_household_day"),
    )

    # Relationships
    household = relationship("Household", back_populates="energy_consumption")
