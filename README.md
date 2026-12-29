# HealthSense AI

O HealthSense AI acompanha as condições de salas de hospitais, clínicas e laboratórios. Ele recebe medições de sensores e mostra quando algum valor está fora do padrão.

O sistema usa dados de exemplo. Não acompanha pacientes, não faz diagnósticos e não substitui equipamentos profissionais.

## O que ele acompanha

- Temperatura e umidade do ar.
- Quantidade de CO2.
- Poeira no ar (PM2.5).
- Barulho e iluminação.
- Alertas quando uma medição parece diferente das demais.

## Como funciona

1. Um simulador cria medições parecidas com as de sensores reais.
2. As medições são enviadas pelo MQTT, um sistema usado para trocar mensagens entre equipamentos.
3. O programa confere os dados e evita guardar a mesma medição duas vezes.
4. Mensagens com erro ficam separadas para consulta.
5. O banco de dados PostgreSQL guarda as medições.
6. A análise com inteligência artificial procura valores fora do padrão.
7. A API (endereço usado por outros programas para consultar os dados) e o painel mostram os resultados.

O projeto também reúne várias medições de uma vez e calcula resumos. Esse processo é chamado de processamento em lote.

## Acessar o painel

Painel público: https://healthsense-ai-p8cf.onrender.com

Endereços da API:

- `/health` — informa se o sistema está funcionando.
- `/api/v1/summary` — mostra os totais.
- `/api/v1/readings` — lista as medições.
- `/api/v1/alerts` — lista os alertas.
- `/api/v1/dead-letter` — mostra as mensagens com erro.
- `/api/v1/aggregates` — mostra os resumos calculados.
- `/docs` — permite testar a API.

## Executar no computador

Você precisa ter o Docker Desktop instalado.

1. Abra o PowerShell na pasta do projeto.
2. Crie o arquivo de configuração:

```powershell
Copy-Item .env.example .env
```

3. Abra o arquivo `.env` e informe uma senha local para o PostgreSQL.
4. Inicie os serviços:

```powershell
docker compose up --build -d db mqtt api consumer
```

5. Abra o painel em http://localhost:8080.

Para executar a demonstração completa no Windows:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\scripts\run-demo.ps1
.\scripts\check-evidence.ps1
```

O primeiro comando libera os scripts somente na janela atual do PowerShell.

Para desligar os serviços sem apagar os dados:

```powershell
docker compose down
```

Para desligar e apagar também os dados locais:

```powershell
docker compose down -v
```

## Testes

Com Python instalado, execute:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

O GitHub Actions também executa os testes e verifica a imagem Docker quando há alterações no projeto.

## Identificação

O identificador configurado como exemplo é `1619`. Confira o número solicitado pela atividade antes de entregar e ajuste `STUDENT_ID`, se necessário.

## Sobre a versão pública

A versão gratuita publicada no Render serve para demonstrar o painel e a API com dados de exemplo. O teste completo de MQTT, PostgreSQL, mensagens repetidas, mensagens inválidas e processamento em lote é feito localmente com Docker Compose.

O plano gratuito pode pausar o site quando não há acesso por algum tempo. Por isso, ele serve para apresentação e testes, mas não para monitoramento contínuo.
