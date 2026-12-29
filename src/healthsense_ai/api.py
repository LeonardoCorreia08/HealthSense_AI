"""API REST stateless e dashboard do HealthSense AI."""

import logging
import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from sqlalchemy import desc, func, select

from healthsense_ai.config import APP_NAME, APP_VERSION, STUDENT_ID
from healthsense_ai.schemas import TelemetryEvent
from healthsense_ai.storage import (
    Alert,
    DeadLetter,
    EventAttempt,
    HourlyAggregate,
    Reading,
    database_is_ready,
    init_db,
    session_scope,
)

DASHBOARD_DIR = Path(__file__).resolve().parents[2] / "dashboard"
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if os.getenv("HEALTHSENSE_DEMO_SEED", "false").strip().lower() == "true":
        from healthsense_ai.demo_seed import seed_demo_data_if_empty

        inserted = seed_demo_data_if_empty()
        logger.info("DEMO_SEED_STARTUP completed inserted=%s", inserted)
    yield


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Monitoramento ambiental simulado para ambientes de saúde. "
        "Não coleta dados de pacientes e não substitui instrumentos certificados."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

if (DASHBOARD_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=DASHBOARD_DIR / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(DASHBOARD_DIR / "index.html")


@app.get("/health")
def health():
    if not database_is_ready():
        raise HTTPException(status_code=503, detail="database unavailable")
    return {
        "status": "ok",
        "service": "healthsense-ai",
        "version": APP_VERSION,
        "student_id": STUDENT_ID,
        "database": "connected",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@app.post("/api/v1/validate")
def validate_input(payload: dict):
    """Valida o contrato sem persistir dados (HTTP 400 para entrada inválida)."""
    try:
        event = TelemetryEvent.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.errors(include_url=False)) from exc
    return {
        "valid": True,
        "student_id": STUDENT_ID,
        "event_id": event.event_id,
        "message": "payload válido; nenhuma leitura foi persistida",
    }


@app.get("/api/v1/summary")
def summary():
    with session_scope() as session:
        readings = session.scalar(select(func.count()).select_from(Reading)) or 0
        attempts = session.scalar(select(func.count()).select_from(EventAttempt)) or 0
        processed = session.scalar(
            select(func.count()).select_from(EventAttempt).where(EventAttempt.status == "processed")
        ) or 0
        duplicates = session.scalar(
            select(func.count()).select_from(EventAttempt).where(EventAttempt.status == "duplicate")
        ) or 0
        invalid = session.scalar(
            select(func.count()).select_from(EventAttempt).where(EventAttempt.status == "invalid")
        ) or 0
        dlq = session.scalar(select(func.count()).select_from(DeadLetter)) or 0
        alerts = session.scalar(select(func.count()).select_from(Alert)) or 0
        anomalies = session.scalar(
            select(func.count()).select_from(Reading).where(Reading.anomaly.is_(True))
        ) or 0
        rooms = session.scalar(select(func.count(func.distinct(Reading.room_id)))) or 0
        latest = session.scalar(select(func.max(Reading.observed_at)))

    return {
        "project": APP_NAME,
        "student_id": STUDENT_ID,
        "total_attempts": int(attempts),
        "readings_processed": int(readings),
        "processed": int(processed),
        "duplicates": int(duplicates),
        "invalid": int(invalid),
        "dead_letter_queue": int(dlq),
        "active_rooms": int(rooms),
        "anomalies_detected": int(anomalies),
        "alerts": int(alerts),
        "latest_reading_at": latest.isoformat() if latest else None,
        "status": "operational",
    }


@app.get("/api/v1/readings")
def readings(limit: int = Query(default=100, ge=1, le=500), room_id: str | None = None):
    with session_scope() as session:
        query = select(Reading).order_by(desc(Reading.observed_at)).limit(limit)
        if room_id:
            query = query.where(Reading.room_id == room_id)
        rows = session.scalars(query).all()
    return {
        "student_id": STUDENT_ID,
        "total": len(rows),
        "items": [
            {
                "event_id": row.event_id,
                "device_id": row.device_id,
                "room_id": row.room_id,
                "metric": row.metric,
                "value": row.value,
                "unit": row.unit,
                "observed_at": row.observed_at.isoformat(),
                "anomaly": row.anomaly,
                "anomaly_score": row.anomaly_score,
                "severity": row.severity,
            }
            for row in rows
        ],
    }


@app.get("/api/v1/alerts")
def alerts(limit: int = Query(default=100, ge=1, le=500)):
    with session_scope() as session:
        rows = session.scalars(select(Alert).order_by(desc(Alert.created_at)).limit(limit)).all()
    return {
        "student_id": STUDENT_ID,
        "total": len(rows),
        "items": [
            {
                "id": row.id,
                "event_id": row.event_id,
                "room_id": row.room_id,
                "metric": row.metric,
                "value": row.value,
                "unit": row.unit,
                "severity": row.severity,
                "anomaly_score": row.anomaly_score,
                "message": row.message,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
    }


@app.get("/api/v1/dead-letter")
def dead_letter(limit: int = Query(default=100, ge=1, le=500)):
    with session_scope() as session:
        rows = session.scalars(select(DeadLetter).order_by(desc(DeadLetter.created_at)).limit(limit)).all()
    return {
        "student_id": STUDENT_ID,
        "total": len(rows),
        "items": [
            {
                "id": row.id,
                "event_id": row.event_id,
                "topic": row.topic,
                "reason": row.reason,
                "raw_payload": row.raw_payload,
                "created_at": row.created_at.isoformat(),
                "reprocessed": row.reprocessed,
            }
            for row in rows
        ],
    }


@app.get("/api/v1/aggregates")
def aggregates(limit: int = Query(default=100, ge=1, le=500)):
    with session_scope() as session:
        rows = session.scalars(
            select(HourlyAggregate).order_by(desc(HourlyAggregate.bucket_start)).limit(limit)
        ).all()
    return {
        "student_id": STUDENT_ID,
        "total": len(rows),
        "items": [
            {
                "bucket_start": row.bucket_start.isoformat(),
                "room_id": row.room_id,
                "metric": row.metric,
                "count": row.count,
                "average": row.average,
                "minimum": row.minimum,
                "maximum": row.maximum,
            }
            for row in rows
        ],
    }

