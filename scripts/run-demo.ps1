$ErrorActionPreference = "Stop"

# Este script sempre começa na pasta principal do projeto.
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
$evidenceDir = Join-Path $repoRoot "evidence\generated"

if (-not (Test-Path .\.env)) {
    throw "Arquivo .env não encontrado. Copie .env.example para .env e informe a senha local do banco de dados."
}

New-Item -ItemType Directory -Force -Path $evidenceDir | Out-Null

Write-Host "[1/8] Limpando os dados da execução anterior..."
docker compose down -v
if ($LASTEXITCODE -ne 0) { throw "Não foi possível limpar a execução anterior." }

Write-Host "[2/8] Montando e iniciando banco de dados, MQTT, API e consumidor..."
docker compose up --build -d db mqtt api consumer
if ($LASTEXITCODE -ne 0) { throw "Não foi possível iniciar os serviços." }

Write-Host "[3/8] Esperando a API responder..."
$deadline = (Get-Date).AddMinutes(2)
do {
    Start-Sleep -Seconds 2
    docker compose ps --status running --services | Out-Null
    try {
        $health = Invoke-RestMethod -Uri "http://localhost:8080/health" -TimeoutSec 3
        if ($health.status -eq "ok") { break }
    } catch { }
} while ((Get-Date) -lt $deadline)
if ($health.status -ne "ok") { throw "A API não respondeu dentro do tempo esperado." }

Write-Host "[4/8] Guardando os testes da API..."
cmd.exe /d /c "chcp 65001>nul & curl.exe -v http://localhost:8080/health > evidence\generated\curl_health_200_1619.txt 2>&1"
$invalid = '{"event_id":"short","student_id":"1619","device_id":"hs-device-1619-waiting-room","room_id":"waiting-room","metric":"temperature","value":"quente","unit":"°C","observed_at":"2026-12-29T12:00:00Z"}'
$invalidPayloadPath = Join-Path $evidenceDir "payload_invalid_1619.json"
[System.IO.File]::WriteAllText($invalidPayloadPath, $invalid, [System.Text.UTF8Encoding]::new($false))
cmd.exe /d /c "chcp 65001>nul & curl.exe -sS -i -H Content-Type:application/json --data-binary @evidence\generated\payload_invalid_1619.json http://localhost:8080/api/v1/validate > evidence\generated\curl_validation_400_1619.txt 2>&1"
if ($LASTEXITCODE -ne 0) { throw "Não foi possível guardar o teste de validação." }

Write-Host "[5/8] Esperando o consumidor se conectar ao MQTT..."
$subscriptionDeadline = (Get-Date).AddSeconds(60)
$consumerReady = $false
do {
    $consumerLogSnapshot = (& docker compose logs --no-color --no-log-prefix consumer 2>&1 | Out-String)
    if ($consumerLogSnapshot -match "MQTT_SUBSCRIBED") {
        $consumerReady = $true
        break
    }
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $subscriptionDeadline)
if (-not $consumerReady) {
    [System.IO.File]::WriteAllText((Join-Path $evidenceDir "logs_consumer_startup_1619.txt"), $consumerLogSnapshot, [System.Text.UTF8Encoding]::new($false))
    throw "O consumidor não confirmou a conexão MQTT em 60 segundos. Consulte evidence\generated\logs_consumer_startup_1619.txt."
}

Write-Host "[6/8] Enviando seis mensagens de teste..."
cmd.exe /d /c "chcp 65001>nul & docker compose run --rm -T simulator > evidence\generated\logs_ingestao_1619.txt 2>&1"
if ($LASTEXITCODE -ne 0) {
    Get-Content (Join-Path $evidenceDir "logs_ingestao_1619.txt")
    throw "O envio das mensagens falhou. Consulte evidence\generated\logs_ingestao_1619.txt."
}
python .\scripts\wait_for_summary.py
if ($LASTEXITCODE -ne 0) { throw "O processamento não terminou com os resultados esperados." }

Write-Host "[7/8] Guardando os resultados do processamento..."
cmd.exe /d /c "chcp 65001>nul & docker compose logs --no-color --no-log-prefix consumer > evidence\generated\logs_processamento_1619.txt 2>&1"
curl.exe -sS http://localhost:8080/api/v1/summary -o evidence\generated\resumo_local_1619.json
curl.exe -sS http://localhost:8080/api/v1/dead-letter -o evidence\generated\dlq_1619.json

Write-Host "[8/8] Guardando informações do container..."
docker history healthsense-ai:1.0.0 | Out-File -Encoding utf8 evidence\generated\docker_history_1619.txt
docker exec healthsense-api whoami | Out-File -Encoding utf8 evidence\generated\container_user_1619.txt
docker compose --profile batch run --rm batch | Out-File -Encoding utf8 evidence\generated\batch_1619.txt

Write-Host "Pronto. Os arquivos de resultado estão em evidence\generated."
Write-Host "Não compartilhe o arquivo .env nem senhas."
