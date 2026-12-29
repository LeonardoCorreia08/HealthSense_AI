# Roteiro do relatório final

Este arquivo orienta a produção do PDF de entrega. Os campos de evidência devem ser preenchidos somente depois de executar o projeto e publicar os serviços reais.

## 1. Identificação

- Projeto: HealthSense AI
- Identificador acadêmico: quatro últimos dígitos do telefone/celular (configurar `STUDENT_ID`; atualmente 1619 provisório).
- Repositório: https://github.com/LeonardoCorreia08/HealthSense_AI
- Endpoint público: preencher depois do deploy.

## 2. Diagrama

Reutilizar o diagrama Mermaid de [ARCHITECTURE.md](ARCHITECTURE.md), exportando para SVG/PNG e inserindo no PDF. Explicar o percurso do evento desde o simulador até PostgreSQL, IA, API e dashboard.

## 3. Justificativas

Descrever PaaS gerenciado, EMQX Serverless, PostgreSQL gerenciado, API FastAPI, worker MQTT, Docker, GHCR, streaming para telemetria, batch para agregações e Isolation Forest para anomalias. Indicar limitações e custo estimado com data de consulta.

## 4. Evidências de execução real

Inserir:
- `curl -v` HTTP 200 em `/health`.
- `curl -v` HTTP 400 em `/api/v1/validate`.
- `docker history healthsense-ai:1.0.0`.
- `docker exec healthsense-api whoami` mostrando `healthsense`.
- Execução CI vermelha da injeção de falha controlada e execução verde do CI normal.
- Logs do simulador e consumidor, mostrando eventos processados, duplicado, DLQ e PUBACK posterior ao commit.
- JSON real de `/api/v1/summary` na nuvem.
- Screenshot do dashboard com dados sintéticos.

## 5. Análise crítica

Explicar que QoS 1 é at-least-once; a idempotência é garantida pela chave primária `event_id`, e o ACK só é enviado após commit. A DLQ recebe entradas inválidas antes do ACK. O Isolation Forest é treinado com baseline sintética para a demonstração; antes de uso real, deve ser re-treinado, validado e acompanhado. O protótipo não é certificado para uso clínico/sanitário.

## 6. Conclusão

Relacionar os componentes aos módulos da disciplina e avaliar os limites do protótipo. Não afirmar que uma implantação, teste, custo ou evidência foi concluído antes de obter a comprovação correspondente.
