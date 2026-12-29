"""Persistência SQLAlchemy compatível com PostgreSQL e SQLite de testes."""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

from healthsense_ai.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class EventAttempt(Base):
    __tablename__ = "event_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    raw_payload: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Reading(Base):
    __tablename__ = "readings"

    event_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    student_id: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    device_id: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    room_id: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    metric: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    anomaly: Mapped[bool] = mapped_column(default=False, nullable=False, index=True)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="normal")


class DeadLetter(Base):
    __tablename__ = "dead_letter_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    topic: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    reprocessed: Mapped[bool] = mapped_column(default=False, nullable=False)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    room_id: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    metric: Mapped[str] = mapped_column(String(24), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    acknowledged: Mapped[bool] = mapped_column(default=False, nullable=False)


class HourlyAggregate(Base):
    __tablename__ = "hourly_aggregates"
    __table_args__ = (
        UniqueConstraint("bucket_start", "room_id", "metric", name="uq_hour_room_metric"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bucket_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    room_id: Mapped[str] = mapped_column(String(96), nullable=False)
    metric: Mapped[str] = mapped_column(String(24), nullable=False)
    count: Mapped[int] = mapped_column(Integer, nullable=False)
    average: Mapped[float] = mapped_column(Float, nullable=False)
    minimum: Mapped[float] = mapped_column(Float, nullable=False)
    maximum: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


_engine = None
_SessionLocal = None


def configure_database(url: str = DATABASE_URL) -> None:
    """Configura a conexão. Usada também pelos testes para isolar o banco."""
    global _engine, _SessionLocal
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("sqlite:///") and ":memory:" not in url:
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    if _engine is not None:
        _engine.dispose()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine_options = {"pool_pre_ping": True, "future": True}
    if url in {"sqlite://", "sqlite:///:memory:"}:
        engine_options["poolclass"] = StaticPool
    _engine = create_engine(url, connect_args=connect_args, **engine_options)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)


configure_database()


def init_db() -> None:
    Base.metadata.create_all(bind=_engine)


@contextmanager
def session_scope():
    if _SessionLocal is None:
        configure_database()
    session = _SessionLocal()
    try:
        with session.begin():
            yield session
    finally:
        session.close()


def database_is_ready() -> bool:
    try:
        with _engine.connect() as connection:
            connection.execute(select(1))
        return True
    except Exception:
        return False

