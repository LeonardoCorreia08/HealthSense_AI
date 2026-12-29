from fastapi.testclient import TestClient

from healthsense_ai.api import app


def test_health_returns_200_and_student_id():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["student_id"] == "1619"
    assert response.json()["database"] == "connected"


def test_validation_endpoint_returns_400_for_invalid_input():
    invalid = {
        "event_id": "short",
        "student_id": "1619",
        "device_id": "hs-device-1619-waiting-room",
        "room_id": "waiting-room",
        "metric": "temperature",
        "value": "muito quente",
        "unit": "°C",
        "observed_at": "2026-12-29T12:00:00Z",
    }
    with TestClient(app) as client:
        response = client.post("/api/v1/validate", json=invalid)
    assert response.status_code == 400


def test_validation_endpoint_returns_200_for_valid_input():
    valid = {
        "event_id": "hs-1619-api-valid-01",
        "student_id": "1619",
        "device_id": "hs-device-1619-waiting-room",
        "room_id": "waiting-room",
        "metric": "temperature",
        "value": 22.5,
        "unit": "°C",
        "observed_at": "2026-12-29T12:00:00Z",
    }
    with TestClient(app) as client:
        response = client.post("/api/v1/validate", json=valid)
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_dashboard_is_served():
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "HealthSense AI" in response.text


def test_demo_seed_populates_public_api_on_startup(monkeypatch):
    monkeypatch.setenv("HEALTHSENSE_DEMO_SEED", "true")

    with TestClient(app) as client:
        response = client.get("/api/v1/summary")

    assert response.status_code == 200
    summary = response.json()
    assert summary["total_attempts"] == 6
    assert summary["readings_processed"] == 4
    assert summary["duplicates"] == 1
    assert summary["invalid"] == 1
    assert summary["dead_letter_queue"] == 1
    assert summary["active_rooms"] == 3
    assert summary["anomalies_detected"] == 1
    assert summary["alerts"] == 1
