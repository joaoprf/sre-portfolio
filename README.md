# SRE Journey | João Pedro Ruas Ferreira

[Portfólio em produção](https://joaoruas.dev) · [Saúde do site](https://joaoruas.dev/#saude) · [Investigações](docs/troubleshooting.md)

Comecei este projeto para praticar os conceitos que venho estudando na minha transição para SRE. O próprio portfólio roda em Kubernetes e foi o ambiente que usei para testar a entrega de novas versões, investigar falhas e trabalhar com GitOps.

## Como acompanho a produção

Montei quatro dashboards no Grafana, com **40 painéis** alimentados pelo Prometheus. Eles respondem a perguntas diferentes: o cluster tem recursos? As réplicas estão prontas? Que respostas o Traefik entrega? O endereço público responde por HTTPS?

Na seção **Saúde do site**, publico o resultado do último teste HTTPS, a taxa de sucesso das amostras em 24 h e 7 dias, a duração do teste, o histórico por hora e a validade do certificado público. Esses indicadores descrevem as amostras observadas; não representam um SLO formal deste portfólio.

Um exemplo: as duas réplicas estavam prontas, mas o navegador recebia **404 ao pedir o favicon**. Cruzei as métricas do Traefik com os logs do NGINX, corrigi a imagem e validei o retorno HTTP 200 após o rollout.

[Arquitetura de observabilidade, dashboards e consultas PromQL](docs/observabilidade.md) · [Investigação do favicon](docs/troubleshooting.md#favicon)

## Arquitetura em produção

```mermaid
flowchart TD
 A[Cliente HTTPS] --> B[Cloudflare]
 B --> C[Traefik: duas réplicas]
 C --> H[Gateway HTTPS / TLS]
 H --> I[HTTPRoute]
 I --> D[Service ClusterIP]
 D --> E[Pod 1: NGINX + Python]
 D --> F[Pod 2: NGINX + Python]
```

O cluster usa K3s. A aplicação tem duas réplicas, readiness e liveness probes, requests e limits de CPU e memória. Desde 07/12/2026, o Gateway HTTPS termina TLS e a HTTPRoute encaminha o tráfego ao Service. O cluster é de nó único.

## Evolução do roteamento — 07/12/2026

Migrei de Ingress para Gateway API em etapas: duas réplicas do Traefik, providers em paralelo, rota de teste por header, HTTPRoute definitiva via Helm e Argo CD, transferência de prioridade e retirada controlada do Ingress. Nenhuma falha HTTPS foi observada no monitoramento; o HTTP inicialmente retornou 522 e foi corrigido com redirecionamento 301 na Cloudflare.

[Estudo de caso: arquitetura antes/depois, decisões, evidências e rollback](docs/gateway-api-migration.md).

## Entrega contínua

```mermaid
flowchart TD
 A[Push na main] --> B[GitHub Actions]
 B --> C[Docker build e teste HTTP]
 C --> D[GHCR: imagem com SHA]
 D --> E[Atualização do Helm Values no Git]
 E --> F[Argo CD Auto-Sync]
 F --> G[Deployment Kubernetes]
```

O GitHub Actions constrói a imagem, testa o container e publica no registry com a tag do commit. Em seguida, atualiza a configuração desejada. O Argo CD monitora a branch main e aplica a versão ao cluster. Self-heal está habilitado e prune permanece desabilitado.

Em 14/12/2026 validei o rollout com duas réplicas. Cada pod estava `2/2 Running`: um container NGINX e um sidecar Python. Conferi o [JSON público](https://joaoruas.dev/live/status.json) e comparei os valores com os exibidos na página.

## Código e exemplos

| Caminho | Conteúdo |
|---|---|
| [Dockerfile](Dockerfile) | Imagem NGINX para o site |
| [site/](site/) | Demonstração HTML e CSS com link para os indicadores reais |
| [helm/](helm/) | Chart e configuração de staging e produção adaptada |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | CI de demonstração: build e teste HTTP, sem deploy |
| [examples/ci/](examples/ci/) | Exemplo do pipeline de produção, inativo |
| [examples/argocd/](examples/argocd/) | Exemplo de Application, sem sincronização automática |
| [docs/gateway-api-migration.md](docs/gateway-api-migration.md) | Estudo de caso da migração de Ingress para Gateway API |
| [examples/monitoring/](examples/monitoring/) | Exemplos sanitizados de Probe, ServiceMonitor e sidecar Python |
| [docs/observabilidade.md](docs/observabilidade.md) | Arquitetura de monitoramento, dashboards e PromQL |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Falhas que investiguei durante o laboratório |

Os exemplos públicos são separados da infraestrutura real. Os values usam NGINX como imagem de demonstração e domínio reservado para exemplos. O repositório privado continua sendo a fonte de verdade da produção.

## Testar localmente

```bash
docker build -t portfolio-demo:local .
docker run --rm -p 127.0.0.1:8080:80 portfolio-demo:local
```

Acesse http://localhost:8080. A demonstração local não inclui o sidecar nem simula medições. O diagrama acima descreve o ambiente de produção.

Para validar os manifests sem alterar o cluster:

```bash
helm lint helm/sre-portfolio -f helm/sre-portfolio/values-staging.yaml
helm template portfolio-demo helm/sre-portfolio -f helm/sre-portfolio/values-production.yaml
```

## Estudos e próximos passos

Já pratiquei Docker, Kubernetes, networking, Linux, Terraform (providers, state, workspaces e drift), Helm, GitHub Actions, Argo CD e Gateway API. Os arquivos Terraform do laboratório permanecem fora desta publicação.

Já uso Prometheus, Grafana e Blackbox Exporter no portfólio e tenho experiência intermediária com SLI, SLO e Error Budget.

### Confiabilidade em produção

Evolução contínua em engenharia de confiabilidade, automação, observabilidade e infraestrutura cloud-native.

| Prioridade | Próximo passo |
|---|---|
| 1 | Alertmanager: regras, roteamento e notificações de ponta a ponta |
| 2 | Loki: centralização e correlação de logs |
| 3 | Kagent: agentes de IA para diagnóstico de Kubernetes, com permissões restritas |
| 4 | Service Mesh: Istio Ambient, identidade, mTLS e políticas |
| 5 | Kubernetes avançado: escalabilidade e troubleshooting |

Terraform avançado, segurança, Azure, monitoramento externo e alertas de burn rate permanecem no roteiro de aprofundamento. Esses itens são planejados, não implementações concluídas.

