# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

WORKDIR /app

LABEL org.opencontainers.image.source="https://github.com/LeonardoCorreia08/HealthSense_AI" \\
      org.opencontainers.image.description="HealthSense AI - Projeto Final Integrador de IoT e IA"

# Dependências são instaladas numa camada anterior à cópia do código para
# aproveitar o cache quando apenas os módulos da aplicação forem alterados.
COPY requirements.txt ./requirements.txt
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

RUN groupadd --gid 10001 healthsense \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin healthsense \
    && mkdir -p /app/data /app/models

COPY --chown=healthsense:healthsense src ./src
COPY --chown=healthsense:healthsense dashboard ./dashboard

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)" || exit 1

CMD ["uvicorn", "healthsense_ai.api:app", "--host", "0.0.0.0", "--port", "8080"]
