# Observabilidade do portfólio

[Voltar ao projeto](../README.md) · [Caso do favicon](troubleshooting.md#favicon)

Uso dois pontos de observação: o Traefik registra tráfego real que chega ao serviço; o Blackbox Exporter testa a URL pública a cada 30 segundos, mesmo sem visitantes. Uma página pode responder 200 enquanto um recurso secundário falha. Por isso acompanho as duas perspectivas.

## De onde vêm os dados

```mermaid
flowchart LR
  P[Prometheus] -->|coleta| N[node-exporter: nó]
  P -->|coleta| K[kube-state-metrics: estado do Kubernetes]
  P -->|coleta| C[kubelet e cAdvisor: consumo]
  P -->|ServiceMonitor| T[Traefik: tráfego HTTP]
  P -->|Probe| B[Blackbox Exporter]
  B -->|HTTPS| S[Endereço público via Cloudflare]
  G[Grafana] -->|PromQL| P
```

## Quatro dashboards, dez painéis em cada

| Dashboard | O que acompanho | Como uso na investigação |
|---|---|---|
| Cluster K3s · Infraestrutura | Alvos, coletas com sucesso e falha, pods em execução, CPU e RAM do nó, consumo e pods por namespace, coleta por job | Verifico se faltam dados antes de investigar a aplicação. |
| Portfólio · Produção | Réplicas desejadas e disponíveis, CPU e memória totais e por pod, consumo relativo aos requests, prontidão e reinícios | Comparo réplicas e verifico se uma nova versão ficou pronta. |
| Portfólio · Tráfego HTTP | Volume, sucesso 2xx/3xx, 4xx, 5xx, requisições por segundo, latência P50/P95/P99, códigos, proporção de erros, 404 e coleta do Traefik | Comparo o percentual com o volume e uso os logs para identificar o caminho afetado. |
| Portfólio · Disponibilidade e SSL | Estado, resposta HTTP, duração, validade do certificado, sucesso no período, duração histórica, DNS, TCP, TLS e histórico de sucesso | Distingo falha de conexão, resposta inesperada e lentidão. |

Organizei os quatro dashboards em uma playlist no Grafana para acompanhamento rotativo. Criei a playlist pela interface; os dashboards são versionados no Git.

## Como entrego mudanças

- **Coleta:** configurei o kube-prometheus-stack via Helm. Um Service interno e um ServiceMonitor permitem coletar métricas das duas réplicas do Traefik. Validei a mudança de 13 para 15 alvos e confirmei que os dois novos retornavam `up = 1`.
- **Dashboards:** o Kustomize gera ConfigMaps a partir dos arquivos JSON. O Argo CD aplica os recursos e o Grafana carrega os dashboards sem importação manual.
- **Sincronização:** na entrega do quarto dashboard, a aplicação de monitoramento ficou `Healthy` e `OutOfSync`: os recursos existentes estavam saudáveis, mas faltava o novo ConfigMap. Sincronizei manualmente e depois habilitei Auto Sync e self-heal, mantendo prune desabilitado. Confirmei a política no cluster; o teste com uma nova alteração ainda está pendente.
- **Teste sintético:** uma aplicação separada do Argo CD instala o Blackbox Exporter via Helm. O recurso Probe usa um módulo que segue redirecionamentos e exige HTTPS e resposta final 200. O exporter permanece interno.

## Consultas que uso no diagnóstico

**A coleta está funcionando nas duas réplicas do Traefik?**

```promql
up{service="traefik-metrics"}
```

Espero uma série por alvo com valor 1. Isso confirma a coleta, não a disponibilidade do site.

**Qual percentual dos testes HTTPS registrados passou nas últimas 24 horas?**

```promql
100 * avg_over_time(probe_success{job="portfolio-https"}[24h])
```

Cada amostra vale 1 ou 0. Se a coleta começou há dez minutos, 100% descreve apenas esses dez minutos. Lacunas não contam como sucesso nem como falha.

**Em qual etapa a verificação gastou tempo?**

```promql
1000 * probe_http_duration_seconds{job="portfolio-https",phase=~"resolve|connect|tls"}
```

Comparo DNS, TCP e TLS em milissegundos. A duração total também inclui outras etapas e não mede a renderização no navegador.

**Quantos dias faltam até o primeiro vencimento na cadeia TLS pública?**

```promql
(probe_ssl_earliest_cert_expiry{job="portfolio-https"} - time()) / 86400
```

Na validação inicial, observei HTTP 200 e cerca de 81 dias restantes. É a cadeia apresentada pela Cloudflare, não uma validação direta do certificado de origem.

## Limites do laboratório

O cluster tem um único nó. Duas réplicas não protegem contra perda desse nó. O teste acessa o endereço público, mas parte do próprio cluster: uma queda da VPS pode interromper também a coleta. Para detectar esse cenário de forma independente, preciso de uma verificação externa.

Configurei retenção de até 7 dias, limitada também a 8 GB. Não uso esse histórico para afirmar disponibilidade mensal. Os dashboards administrativos e os dados brutos permanecem privados.
