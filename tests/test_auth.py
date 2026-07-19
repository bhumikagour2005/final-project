from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.models.user import User

def test_user_registration_success(client: TestClient, db_session: Session):
    response = client.post("/api/v1/auth/register", json={
        "email": "test@energy.com",
        "password": "password123",
        "full_name": "Test User",
        "role": "customer"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@energy.com"
    assert "id" in data
    
    # Check database
    user = db_session.query(User).filter(User.email == "test@energy.com").first()
    assert user is not None
    assert user.full_name == "Test User"

def test_user_registration_duplicate_fails(client: TestClient):
    # admin@energyplatform.com is already pre-seeded in conftest.py
    response = client.post("/api/v1/auth/register", json={
        "email": "admin@energyplatform.com",
        "password": "password123",
        "full_name": "Duplicate Admin",
        "role": "administrator"
    })
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]

def test_user_login_success(client: TestClient):
    response = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "admin123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_user_login_invalid_credentials_fails(client: TestClient):
    response = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 400
    assert "Incorrect email or password" in response.json()["detail"]

def test_profile_protected_route_success(client: TestClient):
    # Log in to get token
    login_res = client.post("/api/v1/auth/login", json={
        "email": "admin@energyplatform.com",
        "password": "admin123"
    })
    token = login_res.json()["access_token"]
    
    # Access profile
    response = client.get("/api/v1/auth/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "admin@energyplatform.com"

def test_profile_protected_route_unauthorized_fails(client: TestClient):
    response = client.get("/api/v1/auth/profile", headers={"Authorization": "Bearer invalidtoken"})
    assert response.status_code == 401
    assert "validate credentials" in response.json()["detail"]
