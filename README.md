<div align="center">
  <img src="assets/instituto-hardware-br.webp" alt="Instituto Hardware BR" width="250">
  <br><br>
  <img src="assets/simbolo-projeto.webp" alt="Símbolo do projeto" width="560">
  <h1>Projeto Final Integrador - HealthSense AI</h1>
  <p><strong>Identificação: 1619</strong></p>
</div>

## Módulo 4 - Computação em Nuvem

**Módulo 4.7 - Projeto Final Integrador: Arquitetura Completa em Nuvem**

Este é o projeto final do Módulo 4. Ele reúne em uma única aplicação os conhecimentos trabalhados nas atividades anteriores.

## Sobre o projeto

O HealthSense AI acompanha as condições de salas de hospitais, clínicas e laboratórios. Ele recebe informações de sensores e mostra quando alguma medição está fora do padrão.

O projeto usa dados de exemplo. Não acompanha pacientes, não faz diagnósticos e não substitui equipamentos profissionais.

## O que é acompanhado

- Temperatura e umidade do ar.
- Quantidade de CO₂.
- Poeira no ar (PM2.5).
- Barulho e iluminação.
- Avisos quando uma medição sai do padrão esperado.

## Como funciona

1. Um programa cria medições parecidas com as de sensores.
2. As medições são enviadas pelo MQTT, usado para trocar mensagens entre equipamentos.
3. O sistema confere os dados e não registra a mesma medição duas vezes.
4. Mensagens com erro ficam separadas para consulta.
5. O banco de dados guarda as medições.
6. A análise procura valores fora do padrão.
7. O painel e a API mostram os resultados.

O sistema também reúne várias medições e calcula resumos.

## Acessar o painel

[**Abrir o painel HealthSense AI**](https://healthsense-ai-p8cf.onrender.com)

A API também pode ser consultada pelos endereços abaixo:

| Endereço | Para que serve |
|---|---|
| `/health` | Mostra se o sistema está funcionando. |
| `/api/v1/summary` | Mostra os totais das medições. |
| `/api/v1/readings` | Lista as medições recebidas. |
| `/api/v1/alerts` | Lista os avisos encontrados. |
| `/api/v1/dead-letter` | Mostra mensagens que tinham erro. |
| `/api/v1/aggregates` | Mostra os resumos calculados. |
| `/docs` | Permite testar a API. |


## Imagem Docker no registry

O GitHub Actions publica a imagem versionada no GitHub Container Registry (GHCR) depois que os testes da branch `main` passam.

- Imagem: `ghcr.io/leonardocorreia08/healthsense-ai:1.0.0`
- Imagem identificada pelo commit: `ghcr.io/leonardocorreia08/healthsense-ai:sha-<commit>`

Para baixar a versão principal:

```powershell
docker pull ghcr.io/leonardocorreia08/healthsense-ai:1.0.0
```

O pacote precisa estar com visibilidade pública para que avaliadores consigam baixá-lo sem autenticação. A configuração é feita em **Packages > healthsense-ai > Package settings > Change visibility > Public**.

## Executar no computador

É necessário ter o Docker Desktop instalado.

1. Abra o PowerShell na pasta do projeto.
2. Crie o arquivo de configuração:

```powershell
Copy-Item .env.example .env
```

3. Abra o arquivo `.env` e informe uma senha local para o banco de dados.
4. Inicie os serviços:

```powershell
docker compose up --build -d db mqtt api consumer
```

5. Abra o painel em [http://localhost:8080](http://localhost:8080).

Para executar o teste completo no Windows sem scripts auxiliares:

1. Abra o PowerShell na pasta do projeto, prepare a pasta de resultados e inicie os serviços:

```powershell
New-Item -ItemType Directory -Force evidence\generated | Out-Null
docker compose down -v
docker compose up --build -d db mqtt api consumer
curl.exe -v http://localhost:8080/health
```

2. Em uma janela do PowerShell, acompanhe os registros do consumidor:

```powershell
docker compose logs -f consumer
```

Espere aparecer a confirmação de conexão MQTT (`MQTT_SUBSCRIBED`). Deixe essa janela aberta.

3. Em outra janela do PowerShell, envie as seis mensagens de teste:

```powershell
docker compose run --rm -T simulator
```

4. Depois que o envio terminar, guarde os registros e consulte os resultados:

```powershell
docker compose logs --no-color --no-log-prefix consumer | Out-File -Encoding utf8 evidence\generated\logs_processamento_1619.txt
curl.exe -sS http://localhost:8080/api/v1/summary -o evidence\generated\resumo_local_1619.json
curl.exe -sS http://localhost:8080/api/v1/dead-letter -o evidence\generated\dlq_1619.json
docker history healthsense-ai:1.0.0 | Out-File -Encoding utf8 evidence\generated\docker_history_1619.txt
docker exec healthsense-api whoami | Out-File -Encoding utf8 evidence\generated\container_user_1619.txt
docker compose --profile batch run --rm batch | Out-File -Encoding utf8 evidence\generated\batch_1619.txt
```

Confira o arquivo `resumo_local_1619.json`: o teste esperado registra quatro medições processadas, uma repetida e uma mensagem na fila de erro. Os resultados também podem ser consultados pelos endereços da API descritos acima.

Para desligar os serviços:

```powershell
docker compose down
```

Para desligar e apagar também os dados locais:

```powershell
docker compose down -v
```

## Testes

Com o Python instalado, execute:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

O GitHub Actions também executa os testes sempre que há alterações no projeto.

## Identificação

O número usado neste projeto é `1619`. Confira se ele corresponde ao número solicitado na atividade antes de entregar.

## Sobre a versão publicada

A versão gratuita no Render apresenta o painel e a API com dados de exemplo. O teste completo, com MQTT, banco de dados, mensagens repetidas e mensagens inválidas, é executado no computador com Docker.

No plano gratuito, o site pode pausar quando fica sem acesso por algum tempo. Os dados locais de demonstração também podem ser recriados quando o serviço inicia. Por isso, essa versão é indicada para apresentação e testes, não para monitoramento contínuo.
