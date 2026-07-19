import pytest
import os
import sys
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to python path to resolve backend imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database.session import Base, get_db
from backend.main import app
from backend.models.user import User
from backend.models.household import Household
from backend.utils.auth import get_password_hash

# SQLite in-memory database engine for unit tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="session")
def engine():
    engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=connection)
    session = SessionLocal()
    
    # Seed default Admin User for authorization tests
    hashed_pass = get_password_hash("admin123")
    admin_user = User(
        email="admin@energyplatform.com",
        hashed_password=hashed_pass,
        full_name="System Administrator",
        role="administrator",
        is_active=True
    )
    session.add(admin_user)
    
    # Seed default test Household
    test_household = Household(
        LCLid="MAC000131",
        stdorToU="ToU",
        Acorn="ACORN-A",
        Acorn_grouped="Wealthy",
        file="block_0"
    )
    session.add(test_household)
    
    session.commit()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
            
    # Swap actual DB session with sqlite mock session
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
