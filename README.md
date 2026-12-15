# SRE Journey | João Pedro Ruas Ferreira

[Portfólio em produção](https://joaoruas.dev)

Comecei este projeto para praticar os conceitos que venho estudando na minha transição para SRE. O próprio portfólio roda em Kubernetes e foi o ambiente que usei para testar a entrega de novas versões, investigar falhas e trabalhar com GitOps.

## Como acompanho a produção

Montei quatro dashboards no Grafana, com **40 painéis** alimentados pelo Prometheus. Eles respondem a perguntas diferentes: o cluster tem recursos? As réplicas estão prontas? Que respostas o Traefik entrega? O endereço público responde por HTTPS?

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
 D --> E[Pod NGINX 1]
 D --> F[Pod NGINX 2]
```

O cluster usa K3s. A aplicação tem duas réplicas, readiness e liveness probes, requests e limits de CPU e memória. Desde 07/12/2026, o Gateway HTTPS termina TLS e a HTTPRoute encaminha o tráfego ao Service. O cluster é de nó único.

## Evolução do roteamento — 07/12/2026

Migrei de Ingress para Gateway API em etapas: duas réplicas do Traefik, providers em paralelo, rota de teste por header, HTTPRoute definitiva via Helm e ArgoCD, transferência de prioridade e retirada controlada do Ingress. Nenhuma falha HTTPS foi observada no monitoramento; o HTTP inicialmente retornou 522 e foi corrigido com redirecionamento 301 na Cloudflare.

[Estudo de caso: arquitetura antes/depois, decisões, evidências e rollback](docs/gateway-api-migration.md).

## Entrega contínua

```mermaid
flowchart TD
 A[Push na main] --> B[GitHub Actions]
 B --> C[Docker build e teste HTTP]
 C --> D[GHCR: imagem com SHA]
 D --> E[Atualização do Helm Values no Git]
 E --> F[ArgoCD Auto-Sync]
 F --> G[Deployment Kubernetes]
```

O GitHub Actions constrói a imagem, testa o container e publica no registry com a tag do commit. Em seguida, atualiza a configuração desejada. O ArgoCD monitora a branch main e aplica a versão ao cluster. Self-heal está habilitado e prune permanece desabilitado.

Em 06/12/2026 validei a imagem atualizada, duas réplicas prontas e a nova página em produção.

## Código e exemplos

| Caminho | Conteúdo |
|---|---|
| [Dockerfile](Dockerfile) | Imagem NGINX para o site |
| [site/](site/) | Código HTML e CSS |
| [helm/](helm/) | Chart e configuração de staging e produção adaptada |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | CI de demonstração: build e teste HTTP, sem deploy |
| [examples/ci/](examples/ci/) | Exemplo do pipeline de produção, inativo |
| [examples/argocd/](examples/argocd/) | Exemplo de Application, sem sincronização automática |
| [docs/gateway-api-migration.md](docs/gateway-api-migration.md) | Estudo de caso da migração de Ingress para Gateway API |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Falhas que investiguei durante o laboratório |

Os exemplos públicos são separados da infraestrutura real. Os values usam NGINX como imagem de demonstração e domínio reservado para exemplos. O repositório privado continua sendo a fonte de verdade da produção.

## Testar localmente

```bash
docker build -t portfolio-demo:local .
docker run --rm -p 127.0.0.1:8080:80 portfolio-demo:local
```

Acesse http://localhost:8080.

Para validar os manifests sem alterar o cluster:

```bash
helm lint helm/sre-portfolio -f helm/sre-portfolio/values-staging.yaml
helm template portfolio-demo helm/sre-portfolio -f helm/sre-portfolio/values-production.yaml
```

## Estudos e próximos passos

Já pratiquei Docker, Kubernetes, networking, Linux, Terraform (providers, state, workspaces e drift), Helm, GitHub Actions, ArgoCD e Gateway API. Os arquivos Terraform do laboratório permanecem fora desta publicação.

Já uso Prometheus, Grafana e Blackbox Exporter em produção. Os próximos passos são publicar indicadores resumidos no site, testar notificações de ponta a ponta, centralizar logs com Loki e estudar Service Mesh com Istio Ambient.

