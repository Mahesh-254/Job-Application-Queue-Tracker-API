import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app

TEST_DATABASE_URL = "sqlite:///./test_job_tracker.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="session", autouse=True)
def cleanup_test_db_file():
    yield
    engine.dispose()
    if os.path.exists("test_job_tracker.db"):
        os.remove("test_job_tracker.db")

client = TestClient(app)

def get_auth_headers():
    client.post("/register", json={"username": "testuser", "password": "password123", "role": "reviewer"})
    login_res = client.post("/login", data={"username": "testuser", "password": "password123"})
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["day"] == 12

def test_unauthenticated_access_blocked():
    response = client.get("/applications")
    assert response.status_code == 401

def test_full_application_lifecycle_and_duplicate_block():
    headers = get_auth_headers()
    payload = {
        "client_name": "Mahesh",
        "company_name": "Stripe",
        "role_title": "Backend Engineer",
        "status": "Submitted",
    }

    # 1. Create application
    create_res = client.post("/applications", json=payload, headers=headers)
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["company_name"] == "Stripe"
    assert data["created_by"] == "testuser"
    app_id = data["id"]

    # 2. Block duplicate submission (409 Conflict)
    dup_res = client.post("/applications", json=payload, headers=headers)
    assert dup_res.status_code == 409

    # 3. Verify paginated list and filter response
    list_res = client.get("/applications?status=Submitted", headers=headers)
    assert list_res.status_code == 200
    body = list_res.json()
    assert body["total"] == 1
    assert body["skip"] == 0
    assert body["limit"] == 100
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == app_id

    # 4. Update status via PATCH
    patch_res = client.patch(f"/applications/{app_id}", json={"status": "Interview"}, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Interview"

    # 5. Delete via reviewer token
    del_res = client.delete(f"/applications/{app_id}", headers=headers)
    assert del_res.status_code == 204

    # 6. Confirm deleted record returns 404
    get_res = client.get(f"/applications/{app_id}", headers=headers)
    assert get_res.status_code == 404

def test_applier_cannot_delete_application():
    reviewer_headers = get_auth_headers()
    create_res = client.post(
        "/applications",
        json={"client_name": "Mahesh", "company_name": "Swiggy", "role_title": "Backend Dev"},
        headers=reviewer_headers,
    )
    app_id = create_res.json()["id"]

    client.post("/register", json={"username": "applier1", "password": "password123", "role": "applier"})
    login_res = client.post("/login", data={"username": "applier1", "password": "password123"})
    applier_headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    del_res = client.delete(f"/applications/{app_id}", headers=applier_headers)
    assert del_res.status_code == 403