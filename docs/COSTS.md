# Custos e premissas de nuvem — modo sem custo

**Objetivo:** executar uma demonstração acadêmica do HealthSense AI sem contratar serviços pagos, utilizando os planos gratuitos existentes. Não é uma arquitetura de produção nem um compromisso de disponibilidade contínua.

**Data de conferência:** 29/12/2026. Limites e regras dos provedores podem mudar; confira o painel antes de ativar qualquer recurso.

## Arquitetura gratuita selecionada

| Serviço | Plano | Custo mensal estimado |
|---|---|---:|
| Render — um Web Service com API + consumidor MQTT no mesmo processo | Free, 512 MB | US$ 0 |
| Supabase — PostgreSQL | Free, até 500 MB | US$ 0 |
| EMQX Cloud — broker MQTT | Serverless, dentro da cota gratuita | US$ 0 |
| GitHub Actions | Cota disponível para repositório público | US$ 0 estimado |
| GitHub Container Registry | Não necessário para este deploy inicial | US$ 0 |
| **Total estimado** | **Todos dentro das cotas gratuitas** | **US$ 0/mês** |

Não será criado um Render Background Worker Starter. A API e o consumidor MQTT serão executados no mesmo Web Service Free através de `python -m healthsense_ai.service`. O processo inicia o consumidor em uma thread de segundo plano e serve a API/dashboard no processo web.

## Limitações que devem constar no relatório

### Render Free

- 512 MB de memória.
- O serviço suspende após 15 minutos sem tráfego de entrada e demora aproximadamente um minuto para voltar quando recebe uma nova requisição.
- Como API e consumidor MQTT compartilham o mesmo serviço, a suspensão também interrompe a conexão MQTT. A ingestão não é contínua enquanto a instância estiver suspensa.
- Adequado para prova de conceito e demonstração sob demanda, não para monitoramento ambiental 24/7.

Referências oficiais:
- https://render.com/pricing
- https://render.com/docs/free

### Supabase Free

- PostgreSQL gerenciado, com 500 MB incluídos por projeto.
- Projetos Free podem pausar após uma semana com pouca atividade.
- Limite de projetos ativos depende do plano/organização.
- Para esta demonstração, usar um projeto separado do Lab 4 dentro da mesma conta/organização, desde que exista cota disponível.

Referências:
- https://supabase.com/pricing
- https://supabase.com/docs/guides/platform/free-project-pausing

### EMQX Serverless Free

- 1 milhão de minutos de sessão por mês.
- 1 GB de tráfego por mês.
- 1 milhão de ações de regras por mês.
- Conexões fora das cotas podem gerar cobrança pay-as-you-go; acompanhar o uso no painel.
- Usar credenciais próprias do HealthSense e MQTT com TLS na porta 8883.

Referências:
- https://www.emqx.com/en/pricing
- https://docs.emqx.com/en/cloud/latest/price/pricing.html

## Contas existentes

Não é necessário abrir novas contas se já houver acesso aos provedores. Reutilize o mesmo login/workspace do Lab 4, criando recursos separados com nomes HealthSense:
- Render: serviço `healthsense-ai`, sem alterar o serviço do Lab 4.
- Supabase: projeto HealthSense separado, na organização existente, sujeito à cota de projetos.
- EMQX: deployment ou conjunto de credenciais/tópico isolado para HealthSense, na conta existente.

Não compartilhar tabelas, senhas ou tópicos do Lab 4 sem necessidade. A separação evita interferência entre as atividades.

## Se precisar de disponibilidade contínua

Monitoramento 24/7 com consumidor MQTT sempre conectado requer compute que não suspenda. O worker contínuo do Render é pago. Essa opção está fora do escopo de custo zero e não deve ser ativada sem autorização expressa.

## Controle de custos

1. Escolher explicitamente Free no Render.
2. Não criar Background Worker.
3. Manter Supabase no Free e controlar o tamanho do banco.
4. Permanecer dentro das cotas do EMQX Serverless.
5. Não ativar Dedicated/Flex, Pro ou recursos pagos.
6. Conferir uso e alertas nos painéis dos provedores.
7. Se qualquer tela indicar upgrade pago ou cobrança, parar e revisar antes de confirmar.
