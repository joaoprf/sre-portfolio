# Troubleshooting do laboratório

## Teste HTTP falhando no CI

O container era iniciado, mas o primeiro curl recebia connection reset (código 56). Ajustei o teste para repetir em condições transitórias com --retry-all-errors e intervalo entre tentativas. O workflow também coleta logs e remove o container ao final.

## GHCR: permission_denied: write_package

O build e o teste funcionavam, mas a publicação era rejeitada. Conferi packages: write no workflow e a permissão do repositório no pacote GHCR. O acesso de Actions estava como Read; alterei para Write e a publicação passou.

## ArgoCD Synced, site desatualizado

O pipeline havia publicado uma imagem nova, mas o Deployment seguia com a tag anterior. Comparei o SHA da imagem em execução com o commit esperado e consultei targetRevision. O ArgoCD ainda monitorava a branch de feature. Corrigi para main e habilitei a sincronização automática. Os dois pods foram substituídos e o conteúdo novo apareceu.

Comandos de diagnóstico (somente leitura):

```bash
kubectl get applications -n argocd
kubectl get application portfolio -n argocd -o jsonpath='{.spec.source.targetRevision}'
kubectl get pods -n sre-lab
kubectl get deployment portfolio-sre-portfolio -n sre-lab -o jsonpath='{.spec.template.spec.containers[*].image}'
```

## Logs e pods de teste

A consulta de logs usando o seletor da release incluía um pod de teste Helm já concluído, cujo container era diferente. Filtrei os pods Running e consultei os logs dos containers da aplicação. Assim confirmei as requisições HTTP atendidas pelas duas réplicas.

<a id="favicon"></a>

## HTTP 404 no favicon com a página principal disponível

**14/12/2026 · Detecção.** Depois de integrar o Traefik ao Grafana, vi quase 50% de respostas 4xx em uma janela com apenas duas requisições estimadas. Antes de interpretar o percentual como uma falha ampla, conferi o volume e os códigos HTTP. Com mais tráfego, o painel passou a indicar cerca de 33 requisições e 3,11% de 4xx. A queda percentual, sozinha, não demonstrava uma correção.

**Diagnóstico.** A página principal, o Service e as duas réplicas responderam com 200 nos testes. Nos logs de acesso do NGINX, encontrei `GET /favicon.ico` com 404. Uma consulta ao recurso com parâmetro único também retornou 404 e `CF-Cache-Status: MISS`. Isso confirmou o problema nesse caminho, mas não explica todos os 404 históricos. O Grafana tornou o erro visível; não há evidência de que o tenha causado.

**Correção.** Adicionei o ícone à imagem de produção pelo Dockerfile e referenciei `/favicon.ico?v=1` no HTML. Após a publicação da imagem, conferi a tag no Deployment, as duas novas réplicas prontas e a conclusão do rollout. A aplicação voltou a aparecer como `Synced` e `Healthy` no Argo CD.

**Validação.** Repeti a consulta de cabeçalhos com um parâmetro novo. Recebi HTTP 200, `Content-Type: image/x-icon` e `CF-Cache-Status: MISS`. Esse teste verificou o recurso novo, não a expiração de todas as cópias antigas em cache.

**Como evitar regressão.** O teste da página inicial não cobre arquivos referenciados no HTML. Um próximo passo é testar também o status e o tipo de conteúdo do favicon na imagem antes da publicação.


## Instalação do monitoramento: comparação GitOps e CRDs

**Sintoma:** a aplicação de monitoramento apresentou erro de comparação da fonte Git. A referência HTTPS não correspondia à configuração SSH do repositório no Argo CD. Alinhei a referência à configuração existente e voltei a verificar a comparação.

**Segundo problema:** a aplicação de CRDs do Prometheus Operator falhou devido ao limite de 262144 bytes de anotações. O client-side apply adicionava a configuração completa à anotação de última aplicação. Configurei `ServerSideApply=true` na Application, mantendo a instalação declarativa.

**Terceiro problema:** o operador iniciou antes de as CRDs estarem disponíveis e não reconciliou os recursos esperados de Prometheus e Alertmanager. Consultei os logs, confirmei que as CRDs estavam Established e reiniciei o operador de forma controlada. Os StatefulSets foram criados e a aplicação voltou a ficar saudável.

Exemplos de diagnóstico somente leitura:

```bash
kubectl get crd
kubectl get deployments,statefulsets,pods -n monitoring
kubectl get applications -n argocd
```

**Aprendizado:** distinguir erro de acesso à fonte, falha de aplicação de manifests e falha de reconciliação do controlador. Não reiniciar componentes antes de verificar os pré-requisitos e os logs. O ajuste de sincronização foi versionado no Git.
