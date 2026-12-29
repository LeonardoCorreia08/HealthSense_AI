# Custos e premissas de nuvem

**Data da estimativa:** 29/12/2026. Valores em USD, baseados nas páginas oficiais consultadas nesta data. Preços, cotas, impostos, câmbio e disponibilidade regional podem mudar; conferir no cadastro antes de ativar serviços.

## Arquitetura de referência estudantil

| Serviço | Plano de referência | Estimativa mensal |
|---|---|---:|
| Render API | Free Web Service | US$ 0 |
| Render Consumer | Starter Worker (512 MB) | US$ 7 |
| Supabase PostgreSQL | Free, 500 MB | US$ 0 |
| EMQX Serverless | Cota mensal gratuita: 1M session minutes, 1 GB tráfego e 1M rule actions | US$ 0 dentro da cota |
| GitHub Actions | Cota incluída no plano/uso público do repositório | US$ 0 estimado para o laboratório |
| GitHub Container Registry | Imagem pública e uso reduzido | US$ 0 estimado |
| **Total base estimado** | **Consumer ativo; demais serviços dentro das cotas** | **US$ 7/mês** |

A estimativa não inclui impostos, variação cambial, excedentes, domínio próprio, tráfego extraordinário, armazenamento extra ou planos pagos do banco/broker.

## Limites importantes

### Render

A tabela oficial lista instância Free com 512 MB e instância de worker pequena (0,5 CPU/512 MB) por US$ 7/mês. O plano Hobby do workspace é US$ 0, mas compute é cobrado por serviço. O Free Web Service suspende após 15 minutos sem tráfego e perde arquivos locais quando suspende/redeploya. Por isso, o banco não é armazenado no filesystem do serviço.

- Referência: https://render.com/pricing
- Limitações Free: https://render.com/docs/free

### Supabase

O Free inclui PostgreSQL com 500 MB por projeto e pode pausar projetos com pouca atividade em uma janela de aproximadamente sete dias. É suficiente para a telemetria simulada de uma demonstração pequena, mas requer backups/exportação manual e controle de volume.

- Referência: https://supabase.com/pricing
- Pausa por inatividade: https://supabase.com/docs/guides/platform/free-project-pausing

### EMQX Serverless

A cota gratuita informada é de 1 milhão de minutos de sessão, 1 GB de tráfego e 1 milhão de ações de regras por mês. Um único consumidor conectado continuamente consome cerca de 43.200 session minutes em 30 dias; o simulador conecta apenas durante a publicação. O projeto deve monitorar a cota e configurar alertas de faturamento.

- Referência: https://www.emqx.com/en/pricing
- Detalhes: https://docs.emqx.com/en/cloud/latest/price/pricing.html

## Cenários

- **Demonstração local:** US$ 0 adicional, usando recursos do próprio computador e imagens públicas.
- **Cloud mínima sempre ligada:** aproximadamente US$ 7/mês para o worker do Render, se o banco e broker permanecerem nas cotas gratuitas.
- **Cloud sem pausa para API e banco:** adicionar compute pago do Render e plano Supabase Pro conforme os preços vigentes. Supabase Pro foi listado a partir de US$ 25/mês; compute e excedentes podem aumentar o total.

## Controle de custos

1. Manter o broker no tier Serverless e desconectar simuladores fora dos testes.
2. Usar dados sintéticos com baixa frequência e payload pequeno.
3. Monitorar os minutos de sessão, tráfego MQTT e ações de regra.
4. Limitar retenção de leituras e DLQ, criar política de arquivamento e não armazenar payloads indefinidamente.
5. Definir limites de orçamento/alertas no provedor e desligar worker/broker quando o trabalho não estiver em avaliação.
