# SRE Journey | João Pedro Ruas Ferreira

[Portfólio em produção](https://joaoruas.dev)

Comecei este projeto para praticar os conceitos que venho estudando na minha transição para SRE. O próprio portfólio roda em Kubernetes e foi o ambiente que usei para testar a entrega de novas versões, investigar falhas e trabalhar com GitOps.

## Arquitetura em produção

```mermaid
flowchart TD
 A[Cliente HTTPS] --> B[Cloudflare]
 B --> C[Traefik / Ingress]
 C --> D[Service ClusterIP]
 D --> E[Pod NGINX 1]
 D --> F[Pod NGINX 2]
```

O cluster usa K3s. A aplicação tem duas réplicas, readiness e liveness probes, requests e limits de CPU e memória. O Ingress encaminha o tráfego HTTPS ao Service.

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

Já pratiquei Docker, Kubernetes, networking, Linux, Terraform (providers, state, workspaces e drift), Helm, GitHub Actions e ArgoCD. Os arquivos Terraform do laboratório permanecem fora desta publicação.

Quero aprofundar observabilidade com Prometheus, Grafana, Loki e alertas, além de Service Mesh com Istio Ambient.

