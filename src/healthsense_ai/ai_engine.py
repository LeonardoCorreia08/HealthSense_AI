"""Detecção não supervisionada de anomalias com Isolation Forest.

O modelo inicial é treinado com uma linha de base sintética e reproduzível para
viabilizar o laboratório sem dados de pacientes. Em implantação real, a linha
de base deve ser substituída por histórico ambiental validado do local.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from healthsense_ai.config import ANOMALY_CONTAMINATION

# Parâmetros didáticos para geração da linha de base simulada: (média, desvio, unidade).
# Não representam limites médicos, sanitários ou regulatórios.
BASELINES: dict[str, tuple[float, float, str]] = {
    "temperature": (22.0, 1.8, "°C"),
    "humidity": (48.0, 8.0, "%"),
    "co2": (650.0, 120.0, "ppm"),
    "pm25": (8.0, 3.0, "µg/m³"),
    "noise": (42.0, 8.0, "dB"),
    "illuminance": (350.0, 90.0, "lux"),
}

_MODELS: dict[str, IsolationForest] = {}


def train_reference_models() -> None:
    rng = np.random.default_rng(1619)
    for index, (metric, (mean, deviation, _unit)) in enumerate(BASELINES.items()):
        reference = rng.normal(loc=mean, scale=deviation, size=1200).reshape(-1, 1)
        model = IsolationForest(
            n_estimators=120,
            contamination=ANOMALY_CONTAMINATION,
            random_state=1619 + index,
        )
        model.fit(reference)
        _MODELS[metric] = model


train_reference_models()


def score_anomaly(metric: str, value: float) -> dict:
    """Retorna classificação e pontuação do modelo para uma leitura."""
    if metric not in _MODELS:
        return {"anomaly": False, "score": 0.0, "severity": "unknown"}

    model = _MODELS[metric]
    sample = np.asarray([[float(value)]], dtype=float)
    prediction = int(model.predict(sample)[0])
    raw_score = float(model.score_samples(sample)[0])
    anomaly = prediction == -1
    mean, deviation, _unit = BASELINES[metric]
    z_score = abs((float(value) - mean) / deviation)
    severity = "normal"
    if anomaly:
        severity = "critical" if z_score >= 4.5 else "warning"

    return {
        "anomaly": anomaly,
        "score": round(-raw_score, 6),
        "severity": severity,
        "z_score": round(z_score, 3),
    }

