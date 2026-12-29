<div align="center">
  <img src="assets/instituto-hardware-br.webp" alt="Instituto Hardware BR" width="250">
  <br><br>
  <img src="assets/simbolo-projeto.webp" alt="Símbolo do projeto" width="560">
  <h1>HealthSense AI</h1>
  <p><strong>Identificação: 1619</strong></p>
</div>

## Módulo 4 - Computação em Nuvem

**Módulo 4.7 - Projeto Final Integrador: Arquitetura Completa em Nuvem**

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

Para executar o teste completo no Windows:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\scripts\run-demo.ps1
.\scripts\check-evidence.ps1
```

O primeiro comando libera a execução dos scripts somente na janela atual do PowerShell. O segundo executa o teste e o terceiro confere se os arquivos de resultado foram criados.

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
