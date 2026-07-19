from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import relationship
from backend.database.session import Base

class BillUpload(Base):
    __tablename__ = "bill_uploads"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    billing_month = Column(String(50), nullable=True)
    bill_amount = Column(Float, nullable=True)
    units_consumed = Column(Float, nullable=True)
    billing_period = Column(String(100), nullable=True)
    consumer_number = Column(String(100), nullable=True)
    meter_reading = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")


class ManualBillEntry(Base):
    __tablename__ = "manual_bill_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    monthly_units = Column(Float, nullable=False)
    current_bill = Column(Float, nullable=False)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    family_members = Column(Integer, nullable=False)
    num_acs = Column(Integer, nullable=False, default=0)
    num_fans = Column(Integer, nullable=False, default=0)
    num_refrigerators = Column(Integer, nullable=False, default=0)
    num_geysers = Column(Integer, nullable=False, default=0)
    num_washing_machines = Column(Integer, nullable=False, default=0)
    num_evs = Column(Integer, nullable=False, default=0)
    solar_installed = Column(Boolean, nullable=False, default=False)
    house_type = Column(String(100), nullable=False)  # Apartment, Detached, Semi-Detached, etc.
    occupancy = Column(String(100), nullable=False)  # High, Medium, Low
    average_daily_usage = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")


class BillPrediction(Base):
    __tablename__ = "bill_predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source_type = Column(String(50), nullable=False)  # "upload" or "manual"
    source_id = Column(Integer, nullable=False)
    next_month_units = Column(Float, nullable=False)
    next_month_bill = Column(Float, nullable=False)
    expected_increase = Column(Float, nullable=False)
    expected_decrease = Column(Float, nullable=False)
    predicted_carbon_emission = Column(Float, nullable=False)
    monthly_saving = Column(Float, nullable=False)
    peak_consumption_hours = Column(String(100), nullable=False)
    efficiency_score = Column(Float, nullable=False)
    carbon_score = Column(Float, nullable=False)
    energy_score = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String(50), nullable=False)  # "user" or "advisor"
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")


class EnergyScore(Base):
    __tablename__ = "energy_scores"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    energy_score = Column(Float, nullable=False)
    carbon_score = Column(Float, nullable=False)
    efficiency_score = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(100), nullable=False)
    recommendation_text = Column(Text, nullable=False)
    potential_savings = Column(Float, nullable=False)
    carbon_reduction = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User")
