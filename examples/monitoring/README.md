# Exemplos públicos de observabilidade

Exemplos adaptados, não utilizados pelo GitOps de produção. Não incluem credenciais, DNS internos reais ou acesso administrativo. Os nomes e o domínio são ilustrativos.

| Arquivo | Objetivo |
|---|---|
| blackbox-values.yaml | Configurar teste HTTP com TLS e status final 200 |
| probe.yaml | Declarar o alvo sintético no Prometheus Operator |
| servicemonitor.yaml | Demonstrar seleção de um Service de métricas |
| status.py | Consultar expressões fixas e publicar apenas um resumo JSON |

## Fluxo

```mermaid
flowchart LR
 B[Blackbox Exporter] -->|HTTPS| S[Site]
 P[Prometheus] -->|Probe| B
 W[Python sidecar] -->|PromQL fixo| P
 W -->|Escrita atômica| V[emptyDir]
 N[NGINX] -->|Leitura| V
 U[Navegador] -->|JSON| N
```

## Pré-requisitos e validação

Os manifests são ilustrativos, não um pacote instalável completo. Para adaptá-los a um cluster de teste, são necessários Prometheus Operator, namespaces, Services, exporter e seletores compatíveis com a configuração do Prometheus. O script espera a API interna e o volume de saída em /out. O volume deve permitir escrita pelo UID do sidecar e leitura pelo NGINX; monte-o somente para leitura no NGINX. Não exponha a API do Prometheus ou do exporter.

O script não aceita consultas ou alvos do navegador. A atualização atômica evita ler arquivos parcialmente escritos. O consumidor precisa verificar o timestamp e distinguir dados ausentes/desatualizados de falha HTTPS. As médias representam apenas amostras coletadas, não cobertura integral da janela.

A página de demonstração local não depende desses exemplos. Consulte [a documentação](../../docs/observabilidade.md) para as decisões, evidências e limitações reais. Os exemplos adaptados não foram executados em um cluster independente.
