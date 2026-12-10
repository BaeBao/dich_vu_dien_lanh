import os

os.environ["AUTH_DISABLED"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./module3_test.db"

from fastapi.testclient import TestClient

from app.database import create_tables, engine
from app.main import app


client = TestClient(app)


def setup_module():
    create_tables()
    from app.main import seed_accounts
    seed_accounts()


def teardown_module():
    from app.database import Base

    Base.metadata.drop_all(bind=engine)


def test_login():
    response = client.post("/api/v1/auth/login", json={
        "username": "admin",
        "password": "Admin123!",
    })
    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert response.json()["access_token"]
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "admin"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["module"] == "member-3"


def test_request_confirm_cancel_flow():
    created = client.post("/api/v1/requests", json={
        "customer_id": 1,
        "location_id": 10,
        "service_id": 3,
        "request_type": "repair",
        "description": "May lanh khong lanh",
        "priority": "high",
    })
    assert created.status_code == 201
    request_id = created.json()["id"]

    confirmed = client.post(f"/api/v1/requests/{request_id}/confirm")
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"

    cancelled = client.post(
        f"/api/v1/requests/{request_id}/cancel",
        json={"reason": "Khach huy lich"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_assignment_flow_and_history():
    technician = client.post("/api/v1/technicians", json={
        "user_id": 101,
        "employee_code": "KTV-001",
        "full_name": "Nguyen Van Ky Thuat",
        "phone": "0909000001",
        "skill": "May lanh",
    })
    assert technician.status_code == 201
    technician_id = technician.json()["id"]

    request_item = client.post("/api/v1/requests", json={
        "customer_id": 2,
        "location_id": 20,
        "service_id": 2,
        "request_type": "maintenance",
    })
    assert request_item.status_code == 201
    request_id = request_item.json()["id"]

    assignment = client.post("/api/v1/assignments", json={
        "request_id": request_id,
        "technician_id": technician_id,
        "assigned_by": 1,
        "note": "Kiem tra may lanh",
    })
    assert assignment.status_code == 201
    assignment_id = assignment.json()["id"]

    accepted = client.post(f"/api/v1/assignments/{assignment_id}/accept")
    assert accepted.status_code == 200
    assert accepted.json()["assignment_status"] == "accepted"

    history = client.get(f"/api/v1/assignments/history/{request_id}")
    assert history.status_code == 200
    assert any(item["action"] == "accepted" for item in history.json())

    same_technician = client.post(f"/api/v1/assignments/{assignment_id}/reassign", json={
        "technician_id": technician_id,
    })
    assert same_technician.status_code == 409
