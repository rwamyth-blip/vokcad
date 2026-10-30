from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["cad_execution"] == "disabled"

def test_plan_is_mock_and_does_not_execute():
    response = client.post("/api/v1/plan", json={
        "prompt": "Create a 4 by 5 metre room outline",
        "discipline": "architecture",
        "project_id": "demo"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "mock"
    assert data["execution_enabled"] is False
    assert len(data["actions"]) >= 1

def test_invalid_discipline_rejected():
    response = client.post("/api/v1/plan", json={
        "prompt": "test", "discipline": "unknown"
    })
    assert response.status_code == 422
