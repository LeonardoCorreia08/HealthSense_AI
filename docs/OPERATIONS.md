# Operação do HealthSense AI

## 1. Pré-requisitos

- Docker Desktop com Docker Compose v2.
- Git e Python 3.12+ para scripts auxiliares.
- PowerShell no Windows.
- Conta GitHub e, para nuvem, contas EMQX Cloud, Supabase e Render.

## 2. Configuração local

Na raiz do projeto:

```powershell
Copy-Item .env.example .env
notepad .env
```

Defina `POSTGRES_PASSWORD` com uma senha local aleatória. Não comite o arquivo `.env`. A configuração do exemplo usa `STUDENT_ID=1619` provisoriamente; altere para os quatro últimos dígitos do telefone/celular exigidos na rubrica, se forem diferentes.

## 3. Executar a demonstração completa

```powershell
.\scripts\run-demo.ps1
.\scripts\check-evidence.ps1
```

O script recria os volumes locais, inicia PostgreSQL, Mosquitto, API e consumidor, envia 4 leituras válidas, republica uma com o mesmo `event_id`, envia uma inválida, aguarda a conclusão e captura evidências.

Contagens do cenário:

- 6 tentativas MQTT recebidas.
- 4 leituras persistidas.
- 1 repetição registrada como duplicada.
- 1 evento inválido armazenado na DLQ.
- O evento com CO₂ elevado deve ser candidato a anomalia pelo Isolation Forest.

## 4. Execução manual

```powershell
docker compose up --build -d db mqtt api consumer
docker compose run --rm simulator --once
python scripts/wait_for_summary.py
docker compose logs --no-color consumer
```

Dashboard: http://localhost:8080  
API docs: http://localhost:8080/docs  
Health: http://localhost:8080/health  
Resumo: http://localhost:8080/api/v1/summary

Batch horário:

```powershell
docker compose --profile batch run --rm batch
curl.exe http://localhost:8080/api/v1/aggregates
```

## 5. Evidências exigidas na rubrica

`scripts/run-demo.ps1` registra saídas em `evidence/generated/` (pasta ignorada pelo Git):

- `curl_health_200_1619.txt`: `curl -v` com HTTP 200.
- `curl_validation_400_1619.txt`: `curl -v` com HTTP 400.
- `docker_history_1619.txt`: histórico de camadas da imagem.
- `container_user_1619.txt`: saída de `docker exec healthsense-api whoami`, esperado `healthsense`.
- `logs_ingestao_1619.txt`: seis publicações MQTT.
- `logs_processamento_1619.txt`: seis decisões, DLQ e ACKs.
- `resumo_local_1619.json` e `dlq_1619.json`.

Para produzir o relatório final, capture também os links das execuções GitHub Actions (uma execução controladamente falha e a execução verde), a URL pública e o JSON retornado diretamente da nuvem. Evidências geradas no futuro não devem ser simuladas ou editadas.

## 6. CI com falha controlada e verde

A CI normal está em `.github/workflows/ci.yml`. Ela executa lint, compilação e testes em push e pull request.

Para obter a evidência de falha sem colocar código quebrado em `main`:

1. Abra Actions no GitHub.
2. Selecione **HealthSense AI — demonstração de CI negativa**.
3. Clique em **Run workflow** e selecione `simulate_failure=true`; a execução deve ficar vermelha.
4. Execute novamente com `simulate_failure=false`; ela deve ficar verde.
5. Salve as URLs das duas execuções para inserir no relatório.

Essa é uma injeção de falha de pipeline, separada do CI normal, e não altera a aplicação.

## 7. Publicação versionada de container

O workflow `.github/workflows/publish-image.yml` publica no GHCR apenas quando uma tag semântica é enviada.

```powershell
git tag v1.0.0
git push origin v1.0.0
```

Tags resultantes: `ghcr.io/leonardocorreia08/healthsense-ai:1.0.0` e `sha-<commit>`. Não há tag `:latest`.

## 8. Configuração cloud

1. EMQX Cloud: crie deployment Serverless, gere credenciais, habilite TLS e copie host/porta/usuário/senha.
2. Supabase: crie projeto PostgreSQL, use a connection string do Session Pooler, configure SSL e mantenha as credenciais fora do Git.
3. Render: use **New > Blueprint** e selecione este repositório e branch `main`.
4. Configure `DATABASE_URL` nos serviços API e Consumer; configure host, usuário e senha MQTT no Consumer.
5. A API pode usar instância Free para demonstração. O Consumer é Background Worker Starter para manter sessão MQTT contínua.
6. Publique a imagem GHCR versionada em vez de usar `:latest` em uma implantação fixa.

## 9. Segurança e privacidade

- Não inserir dados reais de pacientes.
- Não comitar `.env`, chaves, tokens, senhas ou strings de conexão.
- Utilizar credenciais exclusivas e revogar imediatamente qualquer segredo exposto.
- O broker local anônimo fica restrito ao computador; nunca publicar essa configuração na internet.
- O dashboard não autentica usuários nesta versão acadêmica; não disponibilize publicamente dados operacionais reais.
