# Arquitetura do HealthSense AI

## 1. Objetivo e escopo

O HealthSense AI é uma plataforma demonstrativa de observabilidade ambiental para hospitais, clínicas, laboratórios e salas técnicas. O sistema coleta telemetria simulada de temperatura, umidade relativa, CO₂, PM2.5, ruído e iluminância, detecta padrões incomuns e disponibiliza os resultados em uma API REST e dashboard.

O sistema **não coleta dados de pacientes, não faz diagnóstico, não emite certificação ambiental e não substitui instrumentos calibrados, normas aplicáveis ou avaliação profissional**. Valores de linha de base e exemplos de alertas são didáticos e configuráveis.

## 2. Diagrama lógico

```mermaid
flowchart TD
    A[Simuladores / dispositivos IoT] -->|MQTT QoS 1| B[EMQX Serverless]
    B -->|TLS + sessão persistente| C[Consumer MQTT]
    C --> D{Validação do evento}
    D -->|Inválido| E[Dead Letter Queue]
    D -->|Válido| F{event_id já existe?}
    F -->|Sim| G[Registrar duplicado]
    F -->|Não| H[PostgreSQL]
    H --> I[Isolation Forest]
    I --> J[Alertas e leituras]
    H --> K[Batch horário]
    J --> L[API REST FastAPI]
    K --> L
    L --> M[Dashboard web]
    L --> N[Consumidores externos]
    C -. ACK só depois do commit .-> B
```

## 3. Componentes e justificativas

| Camada | Tecnologia | Justificativa |
|---|---|---|
| Dispositivos | Simulador Python | Reproduz sensores sem hardware físico e permite repetir cenários de teste. |
| Mensageria | MQTT QoS 1 | Baixo overhead, adequado à telemetria; permite entrega com confirmação e sessão persistente. |
| Broker cloud | EMQX Serverless | Broker gerenciado, TLS e autenticação; reduz operação de infraestrutura. |
| Consumidor | Python + Paho MQTT | Executa em thread de segundo plano no serviço web gratuito durante a demonstração; implementa ACK manual depois da transação. |
| API | FastAPI | API REST com documentação OpenAPI, validação explícita e execução sem estado de sessão. |
| Banco | PostgreSQL gerenciado | Transações, índices, constraints únicas, JSON/texto de DLQ e persistência compartilhada. |
| IA | scikit-learn Isolation Forest | Método não supervisionado para destacar valores fora da linha de base sem rótulos de anomalia. |
| Batch | SQLAlchemy + job agendado | Recalcula agregações horárias para relatórios, mantendo o fluxo streaming independente. |
| Interface | HTML, CSS e JavaScript | Dashboard leve, servido pela API, sem adicionar uma segunda stack de frontend. |
| Contêiner | Docker | Ambiente reproduzível, camadas ordenadas para cache e processo sem root. |
| CI/CD | GitHub Actions + GHCR | Testes em push/PR e publicação da imagem com tags semânticas versionadas. |
| Deploy | Render Free | Um Web Service Free executa API/dashboard e consumidor MQTT no mesmo processo; a suspensão por inatividade interrompe a ingestão. |

## 4. Modelo de serviço e implantação

O desenho de demonstração é **PaaS gerenciado com planos gratuitos**: um único Web Service Free do Render executa a API e o consumidor MQTT; EMQX Serverless fornece o broker; Supabase Free fornece PostgreSQL. Não há Background Worker pago nesta configuração.

- Serviço web: inicia API HTTP e consumidor MQTT no mesmo contêiner por meio de `python -m healthsense_ai.service`.
- A instância Free suspende após 15 minutos sem tráfego de entrada; durante a suspensão, o consumidor perde a conexão MQTT. Portanto, essa configuração não é 24/7.
- Broker: endpoint MQTT TLS na porta 8883, com credenciais separadas.
- Banco: conexão PostgreSQL via string de conexão protegida em variável de ambiente.
- Registry: imagem pública/privada no GHCR com tags `1.0.0`, `1.0.1` etc. e tag SHA; não publicar `:latest`.
- Desenvolvimento local: Docker Compose com PostgreSQL e Mosquitto; o broker anônimo fica isolado na rede local e só publica a porta em loopback.

O Render Free é usado para a demonstração integrada, sem worker pago. O serviço é reativado pela próxima requisição HTTP, mas não mantém ingestão MQTT durante a suspensão. A arquitetura de custo zero e suas limitações estão em [COSTS.md](COSTS.md).

## 5. Streaming, ACK e DLQ

1. O simulador publica JSON no tópico `healthsense/<STUDENT_ID>/telemetry`, com `event_id`, `device_id`, `room_id`, métrica, valor, unidade e timestamp.
2. O consumidor assina o tópico em QoS 1, com sessão persistente e `manual_ack=True`.
3. O payload é validado. Entrada inválida é registrada na DLQ e em `event_attempts` dentro de uma transação.
4. Para eventos válidos, o consumidor consulta a chave `event_id` e persiste apenas a primeira ocorrência. A constraint de chave primária do PostgreSQL reforça a idempotência.
5. O modelo de IA pontua a leitura; anomalias geram alertas.
6. A transação é commitada. Só depois, a callback envia PUBACK via `client.ack(mid, qos)`.
7. Se a persistência falhar, o consumidor não envia ACK e encerra a conexão para permitir redelivery pelo broker.

A semântica é **at-least-once na entrega MQTT com processamento idempotente no banco**. Não se afirma exactly-once ponta a ponta.

## 6. Batch e IA

- Streaming: ingestão e avaliação de cada leitura à medida que chega.
- Batch: agregações por hora, ambiente e métrica, disparadas por cron ou comando `python -m healthsense_ai.batch --hours 24`.
- IA: Isolation Forest é treinado no bootstrap com uma linha de base sintética determinística para permitir demonstração reproduzível. A implantação real deve treinar/validar com histórico ambiental do estabelecimento, governança de modelo e validação de domínio. Os valores da baseline são somente didáticos.

## 7. Segurança e privacidade

- Nenhuma credencial, token ou arquivo `.env` deve ser versionado.
- Variáveis de nuvem são configuradas no painel do Render.
- TLS é obrigatório para broker externo.
- Broker local anônimo só é publicado em `127.0.0.1`.
- Banco e broker não são expostos publicamente pelo Compose.
- Container executa como UID/GID 10001 (`healthsense`).
- Não coletar nomes, prontuários, imagens, identificadores ou qualquer dado pessoal de pacientes.
- Para implantação real em saúde, exigir revisão de segurança, privacidade, compliance e validação ambiental independente.

## 8. Contratos de API

- `GET /health`
- `POST /api/v1/validate`
- `GET /api/v1/summary`
- `GET /api/v1/readings`
- `GET /api/v1/alerts`
- `GET /api/v1/dead-letter`
- `GET /api/v1/aggregates`

A API não mantém sessão de usuário nem estado de negócio em memória; os dados operacionais são lidos do PostgreSQL.
