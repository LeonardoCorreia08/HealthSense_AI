import json
from datetime import datetime, timezone

from healthsense_ai.processing import process_payload
from healthsense_ai.storage import Alert, DeadLetter, EventAttempt, Reading, session_scope


def valid_event(event_id="hs-1619-test-0001", metric="temperature", value=22.5):
    return {
        "schema_version": "1.0",
        "event_id": event_id,
        "student_id": "1619",
        "device_id": "hs-device-1619-waiting-room",
        "room_id": "waiting-room",
        "metric": metric,
        "value": value,
        "unit": "°C" if metric == "temperature" else "ppm",
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }


def test_event_is_persisted_before_processing_returns():
    result = process_payload(valid_event())
    assert result["status"] == "processed"
    assert result["ack_safe"] is True
    with session_scope() as session:
        assert session.get(Reading, "hs-1619-test-0001") is not None
        attempts = session.query(EventAttempt).all()
        assert len(attempts) == 1
        assert attempts[0].status == "processed"


def test_duplicate_event_id_is_idempotent():
    event = valid_event()
    first = process_payload(event)
    second = process_payload(event)

    assert first["status"] == "processed"
    assert second["status"] == "duplicate"
    with session_scope() as session:
        assert session.query(Reading).count() == 1
        assert session.query(EventAttempt).filter_by(status="duplicate").count() == 1


def test_invalid_event_is_written_to_dead_letter_queue():
    event = valid_event(event_id="hs-1619-invalid-01", value="temperatura alta")
    result = process_payload(json.dumps(event), topic="healthsense/1619/telemetry")

    assert result["status"] == "invalid"
    assert result["ack_safe"] is True
    with session_scope() as session:
        assert session.query(Reading).count() == 0
        assert session.query(DeadLetter).count() == 1
        assert session.query(EventAttempt).filter_by(status="invalid").count() == 1


def test_malformed_json_is_quarantined():
    result = process_payload("{payload quebrado", topic="healthsense/1619/telemetry")
    assert result["status"] == "invalid"
    with session_scope() as session:
        assert session.query(DeadLetter).count() == 1


def test_isolation_forest_flags_extreme_co2_reading():
    result = process_payload(valid_event("hs-1619-anomaly-01", metric="co2", value=2500.0))
    assert result["status"] == "processed"
    assert result["anomaly"] is True
    with session_scope() as session:
        assert session.query(Alert).count() == 1
