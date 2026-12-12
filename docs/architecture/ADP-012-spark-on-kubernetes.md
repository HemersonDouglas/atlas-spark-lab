# ADP-012 — Spark on Kubernetes

## 1. Objetivo

Integrar o Apache Spark ao Kubernetes utilizando o Kubeflow Spark Operator, preservando a arquitetura Spark Standalone existente no Atlas Data Platform.

## 2. Stack tecnológica

| Componente | Versão |
|---|---|
| Apache Spark | 3.5.8 |
| Spark Operator | 2.2.1 |
| Kubernetes | 1.37.0 |
| Minikube | 1.39.0 |
| Java | 11 |
| Imagem da aplicação | atlas-spark-k8s:0.1.0 |

## 3. Arquitetura

```mermaid
flowchart TD
    A[Manifesto SparkApplication] -->|kubectl apply| B[Kubernetes API Server]
    B -->|Recurso observado| C[Spark Operator Controller]
    C -->|Submissão| D[Driver Pod]
    D -->|Solicitação via API| E[Executor Pod]
    D -->|Distribuição de Tasks| E
    E -->|Resultados| D
    C -->|Atualização| F[Status da SparkApplication]
```

### Namespaces

- spark-operator: componentes responsáveis pelo gerenciamento das aplicações Spark.
- processing: recursos relacionados à execução das aplicações de processamento.

## 4. Decisões arquiteturais

- Preservar o ambiente Spark Standalone existente.
- Utilizar Minikube como ambiente Kubernetes de desenvolvimento local.
- Utilizar Spark Operator 2.2.1 para manter a linha Spark 3.5.
- Construir uma imagem derivada da imagem Atlas existente.
- Empacotar a aplicação Python dentro da imagem.
- Externalizar argumentos e configurações através da SparkApplication.
- Utilizar ServiceAccounts e RBAC para controlar permissões.
- Importar a imagem diretamente no Minikube durante o desenvolvimento local.

## 5. Segurança e governança

Foi criado um RBAC complementar para permitir que o Controller registre eventos no namespace spark-operator.

As permissões foram limitadas aos verbos create, patch e update sobre o recurso events.

Os recursos possuem labels para identificação e organização dentro da plataforma Atlas.

## 6. Reprodução do ambiente

Pré-requisitos: Docker Desktop, Minikube, Helm, imagem base atlas-spark:3.5.8 e repositório Atlas.

### Inicializar o cluster

```powershell
minikube start --profile atlas-spok --driver=docker --cpus=2 --memory=3072
```

### Criar namespaces

```powershell
minikube -p atlas-spok kubectl -- apply -f kubernetes/namespaces/
```

### Instalar o Spark Operator

```powershell
helm repo add spark-operator https://kubeflow.github.io/spark-operator
helm repo update

helm install atlas-spark-operator `
    spark-operator/spark-operator `
    --version 2.2.1 `
    --namespace spark-operator `
    --kube-context atlas-spok `
    --values kubernetes/spark-operator/values.yaml `
    --wait `
    --timeout 5m
```

### Aplicar RBAC complementar

```powershell
minikube -p atlas-spok kubectl -- apply `
    -f kubernetes/spark-operator/controller-events-rbac.yaml
```

### Construir e importar a imagem

```powershell
docker build `
    -f docker/spark/Dockerfile.kubernetes `
    -t atlas-spark-k8s:0.1.0 .

minikube -p atlas-spok image load atlas-spark-k8s:0.1.0
```

### Validar e submeter a aplicação

```powershell
minikube -p atlas-spok kubectl -- apply `
    --dry-run=server `
    -f kubernetes/applications/credit-operations-smoke.yaml

minikube -p atlas-spok kubectl -- apply `
    -f kubernetes/applications/credit-operations-smoke.yaml
```

### Consultar execução e logs

```powershell
minikube -p atlas-spok kubectl -- get sparkapplications -n processing

minikube -p atlas-spok kubectl -- logs `
    atlas-credit-operations-smoke-driver `
    -n processing
```

## 7. Evidências da validação

Data: 12/12/2026.

| Indicador | Resultado |
|---|---|
| Estado da SparkApplication | COMPLETED |
| Código de saída do SparkContext | 0 |
| Tentativas de execução | 1 |
| Tempo total | 38 segundos |
| Executors | 1 |
| Tasks concluídas | 3 |
| Operações processadas | 5 |
| Valor total processado | R$ 1.080.000,00 |

### Resultado funcional

| Segmento | Operações | Valor total |
|---|---:|---:|
| Agro | 2 | R$ 350.000,00 |
| Comércio | 2 | R$ 230.000,00 |
| Indústria | 1 | R$ 500.000,00 |
| Total | 5 | R$ 1.080.000,00 |

## 8. Observações técnicas

- O Executor apresentou código de saída 143 após a conclusão das Tasks, compatível com encerramento por SIGTERM.
- O SparkContext encerrou com código 0.
- O evento inicial de FailedMount não impediu a execução.
- O consumo de memória observado após a execução foi de 1,39 GiB de um limite de 3 GiB.
- O pico de consumo durante a execução não foi medido.
- Os event logs foram desabilitados especificamente para este Smoke Test.

## 9. Limitações e evoluções futuras

- Validar integração Kubernetes com PostgreSQL e MinIO.
- Implementar persistência dos event logs.
- Configurar monitoramento e exportação de métricas.
- Avaliar autenticação, segurança e isolamento dos recursos.
- Avaliar gerenciamento de imagens através de um Container Registry.
- Revisar o contexto de build e a configuração do .dockerignore.
- Implementar automação de deploy e CI/CD.
- Validar a reprodução integral do ambiente a partir de uma instalação limpa.

## 10. Conclusão

O Smoke Test confirmou a capacidade do Atlas Data Platform de executar aplicações PySpark através do Spark Operator no Kubernetes.

A validação é restrita ao ambiente local e ao cenário testado, não representando uma certificação de prontidão para produção.