"""Contratos e validação dos eventos de telemetria."""

from datetime import datetime, timezone
from enum import StrEnum
import math

from pydantic import BaseModel, ConfigDict, Field, field_validator

from healthsense_ai.config import STUDENT_ID


class Metric(StrEnum):
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    CO2 = "co2"
    PM25 = "pm25"
    NOISE = "noise"
    ILLUMINANCE = "illuminance"


class TelemetryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_version: str = "1.0"
    event_id: str = Field(min_length=8, max_length=128)
    student_id: str = Field(default=STUDENT_ID, pattern=r"^\d{4}$")
    device_id: str = Field(min_length=3, max_length=96)
    room_id: str = Field(min_length=2, max_length=96)
    metric: Metric
    value: float
    unit: str = Field(min_length=1, max_length=16)
    observed_at: datetime

    @field_validator("value")
    @classmethod
    def value_must_be_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("value deve ser um número finito")
        return value

    @field_validator("observed_at")
    @classmethod
    def timestamp_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("observed_at deve conter fuso horário")
        return value.astimezone(timezone.utc)

    @field_validator("student_id")
    @classmethod
    def student_id_must_match_project(cls, value: str) -> str:
        if value != STUDENT_ID:
            raise ValueError("student_id diferente da identificação configurada")
        return value


class ValidationResponse(BaseModel):
    valid: bool
    student_id: str
    event_id: str
    message: str

