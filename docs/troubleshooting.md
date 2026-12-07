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

