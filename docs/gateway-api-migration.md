# Migração gradual de Ingress para Gateway API

**Data da mudança:** 07/12/2026 · Projeto pessoal de evolução da arquitetura e redução de risco operacional.

## Contexto e objetivo

O portfólio já era servido por NGINX no K3s, com TLS, Cloudflare, Service ClusterIP, Helm e ArgoCD. A evolução para Gateway API separa a configuração do ponto de entrada (GatewayClass e Gateway) das regras da aplicação (HTTPRoute). A intenção foi aprender esse modelo mantendo o caminho anterior disponível durante a validação, sem trocar o controlador ou o backend.

## Antes e depois

```mermaid
flowchart TD
  A[Cliente HTTPS] --> B[Cloudflare]
  B --> C[Traefik / Ingress]
  C --> D[Service ClusterIP]
  D --> E[NGINX 1]
  D --> F[NGINX 2]
```

```mermaid
flowchart TD
  A[Cliente HTTPS] --> B[Cloudflare]
  B --> C[Traefik: duas réplicas]
  C --> D[Gateway HTTPS / TLS]
  D --> E[HTTPRoute]
  E --> F[Service ClusterIP]
  F --> G[NGINX 1]
  F --> H[NGINX 2]
```

Os recursos Gateway e HTTPRoute representam configuração interpretada pelo Traefik, não processos de proxy adicionais. O cluster continua em um único nó: duas réplicas reduzem riscos durante atualização do controlador, mas não garantem alta disponibilidade contra falha do nó.

## Execução e decisões

| Etapa | Decisão e controle de risco |
|---|---|
| 1. Baseline | Conferir Ingress, Service, controlador, CRDs Gateway API e iniciar requisições HTTPS periódicas com parâmetro variável e sem cache. |
| 2. Capacidade | Aumentar Traefik de uma para duas réplicas antes de habilitar o novo provider. Rolling update com maxSurge=1 e maxUnavailable=0; aguardar pods Ready e rollout concluído. |
| 3. Coexistência | Habilitar kubernetesGateway pelo HelmChartConfig do K3s mantendo kubernetesIngress ativo. Verificar os argumentos do controlador e disponibilidade do caminho antigo. |
| 4. Gateway | Criar GatewayClass com controlador traefik.io/gateway-controller e Gateway com listener HTTPS, TLS em modo Terminate, Secret preexistente e rotas restritas ao mesmo namespace. A porta interna do listener é 8443, publicada externamente em 443. Confirmar Accepted, Programmed e ResolvedRefs. |
| 5. Teste isolado | Usar HTTPRoute com match de header X-Gateway-Test: true para o mesmo Service na porta 80, acrescentando X-Routing-Provider: gateway-api na resposta. Validar HTTP 200 pelo caminho público, sem alterar o roteamento padrão. |
| 6. GitOps | Adicionar a HTTPRoute definitiva ao chart Helm: hostname do portfólio, caminho Prefix /, parentRef para listener HTTPS e backend existente. Validar com helm lint e helm template; sincronizar pelo ArgoCD e verificar Accepted e ResolvedRefs. Versionar também o Gateway na configuração desejada. |
| 7. Transferência | Reduzir a prioridade do Ingress para 1, mantendo-o como contingência. O retorno 200 sozinho não prova qual rota venceu: conferir o header de resposta, primeiro externamente e depois diretamente em cada réplica do Traefik. |
| 8. Retirada | Preparar backup do Ingress e plano de retorno. Desabilitar o Ingress nos values de produção, sincronizar e conferir que apenas o recurso antigo precisava de pruning. Como o prune automático estava desativado, remover o Ingress explicitamente após validação. |
| 9. Pós-mudança | Repetir testes públicos HTTPS, redirecionamento HTTP e testes diretos em cada réplica; observar ArgoCD Synced/Healthy e monitoramento. |

## Evidências e limites

- GatewayClass Accepted=True; Gateway Accepted=True e Programmed=True; HTTPRoute definitiva Accepted=True e ResolvedRefs=True.
- Duas réplicas do Traefik prontas após rollout, ambas respondendo HTTP 200 com o header routing identificado.
- HTTPS público retornou HTTP 200 com X-Routing-Provider: gateway-api e cache dinâmico da Cloudflare, inclusive após remover o Ingress.
- O monitoramento periódico não apresentou falhas HTTPS observadas durante a migração, conforme acompanhamento realizado. Não há contagem consolidada de requisições nem garantia de ausência absoluta de interrupções entre amostras.
- HTTP inicialmente retornou 522. A opção Always Use HTTPS da Cloudflare foi habilitada e o acesso HTTP passou a retornar 301 para HTTPS. Esse incidente é distinto do resultado do monitoramento HTTPS.
- ArgoCD retornou Synced e Healthy após a remoção do Ingress.
- A remoção da rota temporária não está confirmada nas evidências disponíveis; verificar separadamente antes de declarar a limpeza completa.

## Validação reproduzível

Exemplos sanitizados, sem endereços de infraestrutura ou credenciais:

```bash
kubectl get gatewayclass
kubectl get gateway,httproute,ingress -n <namespace>
kubectl describe httproute <route> -n <namespace>
kubectl rollout status deployment/traefik -n kube-system
kubectl get applications -n argocd
curl -sSI "https://joaoruas.dev/?probe=$(date +%s)"
curl -sSI http://joaoruas.dev
```

Para testar cada réplica, usar curl com --connect-to apontando para o endereço interno do pod e porta HTTPS do listener, preservando o hostname e SNI. O teste interno utilizou -k para isolar o roteamento; a validação pública sem -k verifica a conexão TLS pública. Conferir status e header em ambos.

## Rollback e aprendizados

Antes da remoção, manter o Ingress funcional, guardar sua definição sanitizada para restauração e conhecer a revisão Git anterior. Se a nova rota falhar, restaurar declarativamente a configuração e prioridade anteriores, sincronizar o ArgoCD e confirmar HTTPS antes de retirar qualquer recurso da Gateway API. Após a remoção, recriar o Ingress a partir da versão anterior e verificar seu funcionamento antes de desativar a rota nova. Não executar rollback às cegas: avaliar a saúde do backend e o estado do controlador. A recuperação deve ser refletida no Git para evitar que o self-heal desfaça alterações emergenciais.

A coexistência permitiu separar a ativação do controlador, a validação da rota e a mudança do tráfego. Headers tornaram o caminho observável; testes por réplica reduziram o risco de uma atualização parcial passar despercebida. O caso também mostrou a importância de validar protocolos separadamente, distinguir estado saudável do ArgoCD de comportamento real da aplicação e compreender a política de pruning antes de excluir recursos.

A documentação é um registro da migração; exemplos públicos são ilustrativos e não são a fonte de verdade do cluster.
