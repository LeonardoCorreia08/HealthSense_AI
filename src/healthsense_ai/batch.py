"""Agregação batch horária das leituras persistidas."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import logging

from healthsense_ai.config import STUDENT_ID
from healthsense_ai.storage import HourlyAggregate, Reading, session_scope

logger = logging.getLogger("healthsense.batch")


def run_batch(hours: int = 24) -> dict:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    groups: dict[tuple[datetime, str, str], list[float]] = defaultdict(list)

    with session_scope() as session:
        readings = session.query(Reading).filter(Reading.observed_at >= since).all()
        for reading in readings:
            bucket = reading.observed_at.astimezone(timezone.utc).replace(
                minute=0, second=0, microsecond=0
            )
            groups[(bucket, reading.room_id, reading.metric)].append(reading.value)

        for (bucket, room_id, metric), values in groups.items():
            existing = (
                session.query(HourlyAggregate)
                .filter_by(bucket_start=bucket, room_id=room_id, metric=metric)
                .one_or_none()
            )
            if existing is None:
                existing = HourlyAggregate(
                    bucket_start=bucket,
                    room_id=room_id,
                    metric=metric,
                    count=len(values),
                    average=sum(values) / len(values),
                    minimum=min(values),
                    maximum=max(values),
                )
                session.add(existing)
            else:
                existing.count = len(values)
                existing.average = sum(values) / len(values)
                existing.minimum = min(values)
                existing.maximum = max(values)

    result = {"student_id": STUDENT_ID, "window_hours": hours, "readings": len(readings), "aggregates": len(groups)}
    logger.info("BATCH_COMPLETED %s", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Agregação batch HealthSense AI")
    parser.add_argument("--hours", type=int, default=24)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(run_batch(args.hours))


if __name__ == "__main__":
    main()
