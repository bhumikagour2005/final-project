from sqlalchemy import Column, Integer, String, Float, DateTime, UniqueConstraint
from backend.database.session import Base

class WeatherDaily(Base):
    __tablename__ = "weather_daily"

    id = Column(Integer, primary_key=True, index=True)
    time = Column(DateTime, unique=True, index=True, nullable=False)  # Date/Time representation
    temperatureMax = Column(Float, nullable=True)
    temperatureMin = Column(Float, nullable=True)
    apparentTemperatureMax = Column(Float, nullable=True)
    apparentTemperatureMin = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    windSpeed = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    cloudCover = Column(Float, nullable=True)
    summary = Column(String(500), nullable=True)
    dewPoint = Column(Float, nullable=True)
    visibility = Column(Float, nullable=True)
    uvIndex = Column(Float, nullable=True)
    moonPhase = Column(Float, nullable=True)


class WeatherHourly(Base):
    __tablename__ = "weather_hourly"

    id = Column(Integer, primary_key=True, index=True)
    time = Column(DateTime, unique=True, index=True, nullable=False)
    temperature = Column(Float, nullable=True)
    apparentTemperature = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    windSpeed = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    cloudCover = Column(Float, nullable=True)
    summary = Column(String(500), nullable=True)
    dewPoint = Column(Float, nullable=True)
    visibility = Column(Float, nullable=True)
