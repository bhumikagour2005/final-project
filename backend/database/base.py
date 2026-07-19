# Import Base and all models so that SQLAlchemy Base.metadata has them
# registered before Alembic or initialization runs.
from backend.database.session import Base
from backend.models.user import User
from backend.models.household import Household
from backend.models.energy import EnergyConsumption
from backend.models.weather import WeatherDaily, WeatherHourly
from backend.models.prediction import Prediction
from backend.models.recommendation import Recommendation
from backend.models.anomaly import Anomaly
from backend.models.report import Report
from backend.models.history import ModelHistory
from backend.models.activity import ActivityLog
from backend.models.bill_models import BillUpload, ManualBillEntry, BillPrediction, ChatHistory, EnergyScore, RecommendationHistory
