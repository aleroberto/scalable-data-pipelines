# Scalable Data Pipelines

Estudo de arquitetura para pipelines de dados escaláveis, com foco em decisões de engenharia, confiabilidade operacional e evolução incremental.

> **Status:** documentação de arquitetura. Este repositório ainda não contém uma implementação executável do pipeline descrito.

## Objetivo

Documentar uma arquitetura de referência que possa ser validada por etapas, sem confundir serviços planejados com componentes já implantados. O desenho considera fontes heterogêneas, ingestão batch e orientada a eventos, processamento distribuído, armazenamento analítico e consumo.

## Escopo e limites

- **Implementado neste repositório:** documentação, diagramas em Mermaid e registros de decisão.
- **Não implementado:** conectores reais, jobs Spark, tópicos Kafka, DAGs Airflow, infraestrutura cloud, catálogo e dashboards.
- **Como validar:** usar os documentos como especificação para um PoC; cada componente só deve ser marcado como implementado após existir código, teste e instrução de execução.

## Arquitetura de referência

```mermaid
flowchart LR
    A[APIs / arquivos / bancos] --> B[Ingestão]
    E[Eventos] --> F[Mensageria]
    B --> C[Landing / Bronze]
    F --> C
    C --> D[Validação de contrato]
    D --> G[Processamento Spark]
    G --> H[Silver]
    H --> I[Gold / produtos de dados]
    I --> J[SQL / BI / ML]
    K[Orquestração] -.coordena.-> B
    K -.coordena.-> G
    L[Catálogo, lineage e qualidade] -.governa.-> C
    L -.governa.-> H
    L -.governa.-> I
    M[Logs, métricas e alertas] -.observa.-> K
    M -.observa.-> G
```

O diagrama é conceitual. Não representa uma implantação existente nem exige que todas as tecnologias sejam adotadas simultaneamente.

## Decisões que precisam ser tomadas

| Tema | Decisão inicial | Quando reconsiderar |
|---|---|---|
| Batch ou streaming | Batch para cargas periódicas; eventos apenas quando latência de negócio justificar | SLA incompatível com batch |
| Formato | Parquet para dados analíticos; formato transacional quando houver necessidade de update/merge | Concorrência, evolução de schema e transações |
| Processamento | Spark quando volume/complexidade justificar processamento distribuído | Dados cabem com folga em processamento local |
| Orquestração | Airflow para dependências, retries e backfills entre tarefas | Fluxo simples que não exige scheduler externo |
| Mensageria | Kafka para eventos duráveis e múltiplos consumidores | Baixo volume ou integração simples |
| Catálogo | Catálogo central com ownership, schema e lineage | Crescimento de domínios e consumidores |
| Segurança | Identidade de workload, menor privilégio e segredos fora do código | Sempre revisar conforme ambiente |

## Confiabilidade operacional

A arquitetura deve tratar explicitamente:

1. **Idempotência:** reexecutar a mesma janela não pode duplicar ou corromper o destino.
2. **Checkpoint:** avançar somente depois da persistência confirmada.
3. **Late-arriving data:** definir janela de correção e política de atualização.
4. **Schema evolution:** compatibilidade, versionamento e rejeição controlada.
5. **Quarentena:** separar registros inválidos sem perder rastreabilidade.
6. **Backfill:** permitir reprocessar períodos com parâmetros explícitos.
7. **Observabilidade:** registrar run ID, origem, janela, contagens, duração, erros e estado final.
8. **SLO:** medir frescor, completude e taxa de falha, não apenas disponibilidade da infraestrutura.

## Plano de validação sugerido

- [ ] **Etapa 1 — PoC local:** arquivos sintéticos, validação de schema e persistência Bronze.
- [ ] **Etapa 2 — Transformação:** Spark, Silver, deduplicação e testes de qualidade.
- [ ] **Etapa 3 — Reprocessamento:** checkpoint, idempotência e backfill.
- [ ] **Etapa 4 — Orquestração:** DAG com retries, dependências e alertas.
- [ ] **Etapa 5 — Escala:** benchmark com volume controlado e comparação de custo/tempo.
- [ ] **Etapa 6 — Governança:** catálogo, lineage, ownership e controle de acesso.

## Estrutura

```text
.
├── README.md
└── docs/
    ├── architecture.md
    └── decisions/
        └── 0001-batch-first.md
```

## Como contribuir

Ao adicionar uma implementação, inclua:

- código executável e dados sintéticos;
- instruções de ambiente e execução;
- testes automatizados;
- diagrama atualizado;
- limitações e decisões registradas;
- evidência do que foi realmente executado.

## Referências técnicas

- [Apache Spark](https://spark.apache.org/docs/latest/)
- [Apache Airflow](https://airflow.apache.org/docs/)
- [Apache Kafka](https://kafka.apache.org/documentation/)
- [Delta Lake](https://docs.delta.io/)
- [Designing Data-Intensive Applications](https://dataintensive.net/)

---

Este repositório é um estudo técnico independente. Tecnologias citadas no desenho são alternativas arquiteturais, não uma declaração de uso em produção.
