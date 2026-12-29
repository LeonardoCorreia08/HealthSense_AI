# HealthSense AI

Plataforma demonstrativa de monitoramento ambiental para hospitais, clínicas e laboratórios usando IoT, MQTT, IA, processamento em streaming e batch, API REST e nuvem.

> O HealthSense AI monitora condições ambientais e infraestrutura. Não coleta dados de pacientes, não realiza diagnóstico e não substitui instrumentos certificados, protocolos sanitários ou avaliação profissional. Os limites usados na demonstração são parâmetros didáticos configuráveis, não normas clínicas ou regulatórias.

## Capacidades

- Telemetria simulada: temperatura, umidade relativa, CO₂, PM2.5, ruído e luminosidade.
- MQTT QoS 1 com ACK manual somente depois do commit no banco.
- Idempotência por `event_id` e isolamento de payloads inválidos em Dead Letter Queue (DLQ).
- PostgreSQL para eventos, tentativas, alertas e agregações.
- Detecção de anomalias não supervisionada por Isolation Forest.
- API REST stateless e dashboard web.
- Processamento streaming e agregação batch.
- Docker Compose, CI e publicação de imagem versionada no GHCR.

## Início rápido

1. Copie `.env.example` para `.env` e defina uma senha local para PostgreSQL.
2. Execute `docker compose up -d --build db mqtt api consumer`.
3. Execute o cenário demonstrativo: `docker compose run --rm simulator --once`.
4. Consulte `http://localhost:8080` e `http://localhost:8080/api/v1/summary`.

No Windows, use `scripts/run-demo.ps1` para gerar a demonstração e as evidências de execução.

## Endpoints

- `GET /health` — verificação de saúde e conectividade com o banco.
- `GET /api/v1/summary` — resumo consolidado de salas, leituras, alertas, duplicados e eventos na DLQ.
- `GET /api/v1/readings` — histórico de telemetria.
- `GET /api/v1/alerts` — alertas ambientais.
- `GET /api/v1/dead-letter` — eventos inválidos isolados.
- `GET /api/v1/aggregates` — agregações produzidas pelo processo batch.
- `POST /api/v1/validate` — validação de entrada sem persistência, útil para demonstrar HTTP 200 e 400.

## Documentação

- [Arquitetura e decisões](docs/ARCHITECTURE.md)
- [Custos e estratégia de nuvem](docs/COSTS.md)
- [Operação e evidências](docs/OPERATIONS.md)
- [Roteiro do relatório final](docs/REPORT_GUIDE.md)

## Identificação acadêmica

A configuração de exemplo usa `STUDENT_ID=1619` como identificador provisório. A rubrica da entrega final solicita os quatro últimos dígitos do telefone/celular; confirme e ajuste `STUDENT_ID` antes de produzir as evidências definitivas. Use apenas quatro dígitos, nunca o número completo.

## Licença

MIT.
