import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import os

from backend.core.config import settings

# Setup logging
os.makedirs(settings.LOGS_DIR, exist_ok=True)
logger.add(
    os.path.join(settings.LOGS_DIR, "backend.log"),
    rotation="10 MB",
    retention="10 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

from backend.utils.errors import PlatformError, platform_exception_handler

# Initialize FastAPI App
app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API for the AI-Powered Energy Analytics Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Register custom exception handler
app.add_exception_handler(PlatformError, platform_exception_handler)


# CORS Middleware Configurations
# In production, specify allowed origins instead of wildcards
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware for request logging and profiling
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    logger.info(
        f"Method: {request.method} | Path: {request.url.path} | "
        f"Status: {response.status_code} | Duration: {duration:.4f}s"
    )
    return response

# Root Healthcheck Endpoint
@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "timestamp": time.time()
    }

from backend.api.endpoints.data import router as data_router
from backend.api.endpoints.auth import router as auth_router
from backend.api.endpoints.analytics import router as analytics_router
from backend.api.endpoints.services import router as services_router
from backend.api.endpoints.bill import router as bill_router
from backend.api.endpoints.chat import router as chat_router

# This will be replaced with actual routers as modules are implemented
@app.get(f"{settings.API_V1_STR}/health", tags=["Health"])
def api_v1_health():
    return {
        "status": "healthy",
        "version": "v1"
    }

# Mount Routers
app.include_router(data_router, prefix=settings.API_V1_STR, tags=["Data & ETL"])
app.include_router(auth_router, prefix=settings.API_V1_STR + "/auth", tags=["Authentication"])
app.include_router(analytics_router, prefix=settings.API_V1_STR, tags=["Analytics"])
app.include_router(services_router, prefix=settings.API_V1_STR, tags=["Services"])
app.include_router(bill_router, prefix=settings.API_V1_STR, tags=["Electricity Bill Management"])
app.include_router(chat_router, prefix=settings.API_V1_STR, tags=["AI Energy Advisor"])

@app.on_event("startup")
def startup_event():
    from backend.database.session import engine, Base
    # Import all models to ensure they register on metadata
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
    
    logger.info("Initializing database schema mappings...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully.")
    
    # Auto-seed default admin user if database is empty
    from backend.database.session import SessionLocal
    db = SessionLocal()
    try:
        admin_exists = db.query(User).filter(User.email == "admin@energyplatform.com").first()
        if not admin_exists:
            from backend.utils.auth import get_password_hash
            hashed_pass = get_password_hash("admin123")
            admin_user = User(
                email="admin@energyplatform.com",
                hashed_password=hashed_pass,
                full_name="System Administrator",
                role="administrator",
                is_active=True
            )
            db.add(admin_user)
            db.commit()
            logger.info("Default administrator 'admin@energyplatform.com' seeded successfully.")
    except Exception as e:
        logger.error(f"Failed to seed default admin: {str(e)}")
    finally:
        db.close()





if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
