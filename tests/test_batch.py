from datetime import datetime, timezone

from healthsense_ai.batch import run_batch
from healthsense_ai.processing import process_payload
from healthsense_ai.storage import HourlyAggregate, session_scope


def test_batch_creates_hourly_aggregates():
    for index, value in enumerate((22.0, 23.0)):
        process_payload({
            "event_id": f"hs-1619-batch-{index:04d}",
            "student_id": "1619",
            "device_id": "hs-device-1619-waiting-room",
            "room_id": "waiting-room",
            "metric": "temperature",
            "value": value,
            "unit": "°C",
            "observed_at": datetime.now(timezone.utc).isoformat(),
        })

    result = run_batch(hours=24)
    assert result["readings"] == 2
    assert result["aggregates"] == 1
    with session_scope() as session:
        aggregate = session.query(HourlyAggregate).one()
        assert aggregate.count == 2
        assert aggregate.average == 22.5
