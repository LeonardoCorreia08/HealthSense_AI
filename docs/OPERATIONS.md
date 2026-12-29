# Documento de Operações — HealthSense AI

**Versão:** 1.0.0  
**Repositório:** https://github.com/LeonardoCorreia08/HealthSense_AI  
**Identificador:** 1619 (provisório; confirmar os quatro últimos dígitos do telefone/celular exigidos na atividade).

Este manual descreve a execução local, a validação, a resolução de problemas e a implantação em nuvem. A demonstração local já foi executada e validada. A nuvem só deve ser considerada concluída após comprovar uma URL pública, conexão MQTT remota e dados processados no PostgreSQL gerenciado.

---

## 1. Modos de operação

### 1.1 Local — desenvolvimento e demonstração

O Docker Compose inicia PostgreSQL 16, Mosquitto, API FastAPI, dashboard e consumidor MQTT. O simulador e o processamento Batch são executados sob demanda.

O broker local aceita conexões anônimas e publica a porta somente em 127.0.0.1. Essa configuração é exclusiva para desenvolvimento local e não deve ser exposta à Internet.

**Execução local comprovada:** 6 eventos recebidos, 4 leituras persistidas, 1 duplicidade, 1 evento inválido na DLQ, 1 anomalia, 1 alerta e 4 agregações Batch.

### 1.2 Nuvem — quando a atividade exigir URL pública

A arquitetura sem custo adicional utiliza um único Render Web Service Free, que executa API/dashboard e consumidor MQTT no mesmo processo; Supabase Free para PostgreSQL; e EMQX Serverless dentro das cotas gratuitas. Não será criado Background Worker pago.

A nuvem não é necessária para o software funcionar. Ela é necessária quando a rubrica exigir endpoint público, serviços gerenciados ou evidência de execução remota.

**Não é necessário criar outra conta Render por causa do HealthSense AI.** A mesma conta/workspace usada no Lab 4 pode hospedar outros serviços. O HealthSense deve ter um serviço próprio chamado healthsense-ai, sem substituir o serviço do Lab 4. API e consumidor executam no mesmo serviço gratuito para evitar cobrança de worker. O Render Free suspende o serviço após 15 minutos sem tráfego de entrada; durante a suspensão a conexão MQTT também cai. Essa configuração serve para demonstração sob demanda, não para monitoramento 24/7.

---

## 2. Pré-requisitos locais

- Windows 10/11;
- Docker Desktop com Docker Compose v2;
- PowerShell;
- Git e Python 3.12+ disponíveis no computador.

Abra o PowerShell na raiz do projeto:

~~~powershell
cd D:\Github\HealthSense_AI
~~~

### 2.1 Configurar o ambiente

Crie o arquivo .env somente se ainda não existir:

~~~powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
notepad .env
~~~

Para o Compose local, defina uma senha descartável para PostgreSQL e mantenha MQTT sem usuário/senha:

~~~env
STUDENT_ID=1619
POSTGRES_PASSWORD=uma-senha-local-descartavel
MQTT_HOST=mqtt
MQTT_PORT=1883
MQTT_TLS=false
MQTT_TOPIC=healthsense/1619/telemetry
MQTT_USERNAME=
MQTT_PASSWORD=
~~~

Não compartilhe a senha e nunca versione o arquivo .env. Valide a configuração:

~~~powershell
docker compose config --quiet
~~~

---

## 3. Executar a demonstração local

Se o PowerShell bloquear scripts, libere somente a sessão atual:

~~~powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
~~~

Na raiz do projeto, execute:

~~~powershell
.\scripts\run-demo.ps1
~~~

O script:
1. encerra a execução anterior e recria os volumes da demonstração;
2. constrói a imagem e inicia PostgreSQL, Mosquitto, API e consumidor;
3. aguarda a API responder em /health;
4. captura evidências HTTP 200 e HTTP 400;
5. aguarda MQTT_SUBSCRIBED e publica seis eventos;
6. aguarda o processamento e captura resumo e DLQ;
7. registra histórico Docker, usuário do contêiner e execução Batch.

**Atenção:** run-demo.ps1 executa docker compose down -v. Isso apaga os volumes locais e os dados anteriores do banco/Mosquitto desta demonstração. Não execute quando precisar preservar esses dados.

### 3.1 Validar as evidências

~~~powershell
.\scripts\check-evidence.ps1
~~~

Resultado esperado:

~~~text
EVIDENCE_CHECK_OK student_id=1619 processed=4 duplicate=1 dlq=1 user=healthsense
~~~

### 3.2 Endereços locais

| Recurso | Endereço |
|---|---|
| Dashboard | http://localhost:8080 |
| Documentação API | http://localhost:8080/docs |
| Saúde | http://localhost:8080/health |
| Resumo | http://localhost:8080/api/v1/summary |
| Leituras | http://localhost:8080/api/v1/readings |
| Alertas | http://localhost:8080/api/v1/alerts |
| DLQ | http://localhost:8080/api/v1/dead-letter |
| Agregações | http://localhost:8080/api/v1/aggregates |

### 3.3 Comandos manuais

~~~powershell
docker compose up --build -d db mqtt api consumer
docker compose run --rm simulator
docker compose --profile batch run --rm batch
docker compose logs --no-color consumer
~~~

Parar os serviços preservando os volumes:

~~~powershell
docker compose down
~~~

Apagar também os volumes e os dados locais:

~~~powershell
docker compose down -v
~~~

---

## 4. Solução de problemas

### Porta 8080 ocupada

~~~powershell
docker ps --filter "publish=8080"
~~~

Se o contêiner identificado for o serviço antigo do Lab 4 (iot-api-1619) e a atividade já estiver encerrada, pare somente esse contêiner:

~~~powershell
docker stop iot-api-1619
~~~

Isso não apaga o projeto, a imagem ou o contêiner. Para reativá-lo:

~~~powershell
docker start iot-api-1619
~~~

### Consumidor não recebe mensagens

Confira o estado e os logs:

~~~powershell
docker compose ps
docker compose logs --no-color mqtt
docker compose logs --no-color consumer
~~~

O consumidor precisa registrar MQTT_SUBSCRIBED antes da publicação. O script de demonstração aguarda essa confirmação.

### Resumo permanece zerado

Verifique os arquivos evidence\generated\logs_ingestao_1619.txt e logs_processamento_1619.txt. Confira se simulador, consumidor e API usam o mesmo STUDENT_ID e o mesmo tópico.

---

## 5. Evidências locais

Os arquivos são gerados em evidence\generated\ e não devem ser editados para simular resultados.

| Arquivo | Conteúdo |
|---|---|
| curl_health_200_1619.txt | resposta HTTP 200 de /health |
| curl_validation_400_1619.txt | resposta HTTP 400 da validação |
| logs_ingestao_1619.txt | seis publicações MQTT |
| logs_processamento_1619.txt | decisões, duplicidade, DLQ e ACKs |
| resumo_local_1619.json | resumo real da API local |
| dlq_1619.json | evento inválido persistido na DLQ |
| docker_history_1619.txt | histórico de camadas da imagem |
| container_user_1619.txt | usuário não-root healthsense |
| batch_1619.txt | resultado do processamento Batch |
| payload_invalid_1619.json | payload usado no teste HTTP inválido |

A validação atual confirmou as contagens esperadas. Preserve esses arquivos para o relatório.

---

## 6. GitHub Actions e imagem Docker

A CI principal está em .github/workflows/ci.yml. Ela executa lint, compilação, testes automatizados, construção Docker e verificação do UID 10001.

Histórico: https://github.com/LeonardoCorreia08/HealthSense_AI/actions

A publicação versionada no GitHub Container Registry é feita por .github/workflows/publish-image.yml, quando uma tag semântica é enviada. Ela não é necessária para executar a demonstração local.

O workflow de falha controlada, se mantido, serve somente para demonstrar uma execução negativa da CI. A falha intencional não altera o código da aplicação.

---

## 7. Nuvem reaproveitando as contas existentes

### 7.1 Render — mesma conta do Lab 4

Entre na mesma conta Render usada no Lab 4 e selecione o mesmo workspace, se disponível. O render.yaml define somente um serviço: healthsense-ai, Web Service Free. O comando python -m healthsense_ai.service inicia a API e o consumidor MQTT no mesmo processo. Não crie Background Worker.

Crie os recursos do HealthSense com esses nomes, sem substituir nem alterar iot-lab4-1619. O Render permite vários serviços no mesmo workspace; cada serviço tem seu próprio consumo de computação. O plano selecionado é Free; não aceite upgrade nem crie recursos pagos. Consulte os limites atuais:

- https://render.com/pricing
- https://render.com/docs/blueprint-spec
- https://render.com/docs/multi-service-architecture

### 7.2 Supabase — mesma conta, projeto separado

Se já existe uma conta Supabase, reutilize o mesmo login. Crie um projeto separado para HealthSense AI dentro da organização disponível, para não misturar as tabelas com o Lab 4. Configure a conexão PostgreSQL com SSL nos serviços API e Consumer.

A string completa deve ser inserida como segredo no painel do Render, nunca neste documento ou no GitHub. Confira os limites de projetos do plano antes de criar outro:

- https://supabase.com/dashboard
- https://supabase.com/docs/guides/platform

### 7.3 EMQX Cloud — mesma conta, deployment separado

Se já possui uma conta EMQX Cloud, reutilize-a. Crie um projeto/deployment dedicado ao HealthSense para separar o broker e as credenciais de outros trabalhos.

No Serverless:
1. copie o hostname do broker;
2. crie usuário e senha em Authentication;
3. use MQTT sobre TLS na porta 8883;
4. configure o tópico healthsense/1619/telemetry;
5. armazene credenciais somente nas variáveis protegidas do Render;
6. acompanhe a cota gratuita: 1 milhão de minutos de sessão, 1 GB de tráfego e 1 milhão de ações de regras por mês.

Serverless exige TLS e autenticação; a porta padrão MQTT/TLS é 8883:

- https://docs.emqx.com/en/cloud/latest/quick_start/introduction.html
- https://docs.emqx.com/en/cloud/latest/connect_to_deployments/deploy_mqtt_broker.html

---

## 8. Variáveis de ambiente na nuvem

### API (healthsense-ai-api)

- STUDENT_ID: identificador acadêmico confirmado;
- DATABASE_URL: conexão PostgreSQL do Supabase;
- ANOMALY_CONTAMINATION: 0.03;
- PYTHONPATH: /app/src.

### Consumidor (healthsense-ai-consumer)

- STUDENT_ID: o mesmo identificador da API;
- DATABASE_URL: a mesma base PostgreSQL do HealthSense;
- MQTT_HOST: hostname do deployment EMQX, sem protocolo;
- MQTT_PORT: 8883;
- MQTT_TLS: true;
- MQTT_USERNAME e MQTT_PASSWORD: credenciais cadastradas no EMQX;
- MQTT_TOPIC: healthsense/1619/telemetry;
- ANOMALY_CONTAMINATION: 0.03;
- PYTHONPATH: /app/src.

Insira segredos diretamente no painel dos provedores. Nunca os inclua em commits, capturas públicas ou relatórios.

---

## 9. Validação da implantação em nuvem

A nuvem só poderá ser considerada concluída depois de comprovar:
1. API pública retornando HTTP 200 em /health;
2. dashboard acessível pela URL pública;
3. consumidor conectado ao EMQX com autenticação e TLS;
4. publicação de eventos sintéticos no tópico correto;
5. processamento confirmado no PostgreSQL do Supabase;
6. resumo da API retornando contadores obtidos da nuvem;
7. captura de tela do dashboard com dados sintéticos.

Não apresente a execução local como se fosse uma execução em nuvem. São evidências distintas.

---

## 10. Segurança, custos e limites

- Não utilizar dados pessoais ou dados reais de pacientes.
- Não versionar .env, senhas, tokens ou strings de conexão.
- O MQTT anônimo é exclusivo do ambiente local.
- A API pública de demonstração não possui autenticação de usuários; não publique dados operacionais reais.
- O Isolation Forest usa baseline sintética e não constitui avaliação clínica ou sanitária.
- O protótipo não é certificado e não substitui instrumentos ambientais calibrados.
- Confira custos, cotas e limites dos provedores antes de ativar serviços pagos.
- Para desligar a demonstração local, use docker compose down.
- Encerre recursos na nuvem pelo painel dos provedores depois de guardar as evidências necessárias.

---

## 11. Estado comprovado

**Comprovado localmente:** Docker Compose, PostgreSQL, Mosquitto, API FastAPI, dashboard local, consumidor MQTT, idempotência, DLQ, ACK após processamento, detecção de uma anomalia no cenário sintético, Batch e verificação das evidências.

**Pendente de configuração externa:** projeto Supabase, deployment EMQX Cloud, serviços Render, URL pública, resumo real da nuvem e screenshot do dashboard remoto.

O relatório final deve distinguir os estados comprovados dos itens pendentes e não declarar como concluído nenhum serviço externo que ainda não tenha sido implantado e testado.
