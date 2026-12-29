$ErrorActionPreference = "Stop"
$folder = ".\evidence\generated"
$required = @(
  "logs_ingestao_1619.txt",
  "logs_processamento_1619.txt",
  "resumo_local_1619.json",
  "dlq_1619.json",
  "docker_history_1619.txt",
  "container_user_1619.txt",
  "curl_health_200_1619.txt",
  "curl_validation_400_1619.txt"
)

foreach ($file in $required) {
  $path = Join-Path $folder $file
  if (-not (Test-Path $path)) { throw "Está faltando o arquivo: $file" }
}

$summary = Get-Content (Join-Path $folder "resumo_local_1619.json") -Raw | ConvertFrom-Json
if ($summary.readings_processed -ne 4 -or $summary.duplicates -ne 1 -or $summary.dead_letter_queue -ne 1) {
  throw "Os números do resumo não correspondem ao teste esperado."
}

$ingest = Get-Content (Join-Path $folder "logs_ingestao_1619.txt") -Raw
$process = Get-Content (Join-Path $folder "logs_processamento_1619.txt") -Raw
if (($ingest | Select-String -Pattern "PUBLISHED sequence=" -AllMatches).Matches.Count -ne 6) { throw "O arquivo de envio não mostra as seis mensagens." }
if (($process | Select-String -Pattern "EVENT_ACKED" -AllMatches).Matches.Count -ne 6) { throw "Não foram encontrados os registros de confirmação das seis mensagens." }
if (-not $process.Contains("status=duplicate")) { throw "O registro da mensagem repetida não foi encontrado." }
if (-not $process.Contains("status=invalid")) { throw "O registro da mensagem com erro não foi encontrado." }

$user = (Get-Content (Join-Path $folder "container_user_1619.txt") -Raw).Trim()
if ($user -ne "healthsense") { throw "O container está usando um usuário diferente do esperado: $user" }

Write-Host "EVIDENCE_CHECK_OK student_id=$($summary.student_id) processed=4 duplicate=1 dlq=1 user=$user"
