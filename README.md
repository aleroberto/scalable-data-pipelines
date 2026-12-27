# Scalable Data Pipelines

Estudo prático de engenharia de dados: arquitetura documentada e uma implementação local executável de pipeline batch incremental.

> **Status:** referência local funcional em Python, com dados sintéticos e testes automatizados. Não é uma plataforma distribuída nem uma implantação em cloud.

## O que existe no repositório

- Pipeline executável **Bronze → Silver → Gold**.
- Bronze imutável por hash do conteúdo do lote.
- Validação e normalização de registros, com quarentena para entradas inválidas.
- Merge incremental por chave de negócio e timestamp de atualização.
- Agregação Gold por data e status.
- Testes de idempotência, atualização incremental e quarentena.
- CI com execução dos testes e do exemplo.

## Executar localmente

Requer Python 3.11 ou superior.

```bash
python -m venv .venv
source .venv/bin/activate
# No Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
python -m pytest -q
python src/pipeline.py --source data/input/events.csv --output data/output
```

O pipeline imprime um resumo JSON com o hash do lote, contagens e caminhos de saída. Os resultados são gravados em:

```text
data/output/
├── bronze/       # um arquivo JSONL por conteúdo de lote
├── silver/       # estado consolidado por event_id
├── quarantine/   # registros inválidos, identificados por lote
└── gold/         # agregação diária por status
```

Para observar o comportamento incremental, altere uma linha do CSV de exemplo mantendo o mesmo `event_id` e avance `updated_at`. Execute novamente: a versão mais recente deve prevalecer na Silver. Repetir exatamente o mesmo arquivo não cria um segundo arquivo Bronze nem duplica registros Silver.

## Contrato de entrada

O CSV exige as colunas:

| Campo | Regra |
|---|---|
| `event_id` | Chave de negócio não vazia |
| `customer_id` | Identificador não vazio |
| `event_date` | Data ISO `YYYY-MM-DD` |
| `amount` | Decimal finito e não negativo |
| `status` | `approved`, `pending` ou `cancelled` |
| `updated_at` | Timestamp ISO com timezone |

Registros inválidos são isolados em quarentena com número da linha, motivo e conteúdo original. Colunas obrigatórias ausentes impedem a execução, pois representam quebra do contrato do arquivo.

## Arquitetura

```mermaid
flowchart LR
    A[CSV de origem] --> B[Leitura e hash do lote]
    B --> C[Bronze JSONL imutável]
    B --> D[Validação e normalização]
    D -->|válidos| E[Merge incremental]
    D -->|inválidos| Q[Quarentena]
    E --> F[Silver por event_id]
    F --> G[Agregação diária]
    G --> H[Gold CSV]
```

A implementação está deliberadamente desacoplada de Spark, Airflow e Kafka. A arquitetura conceitual para evolução distribuída permanece em [docs/architecture.md](docs/architecture.md).

## Decisões e limites conhecidos

- O hash SHA-256 do arquivo identifica um lote pelo conteúdo; não é uma chave de negócio.
- A Silver usa `event_id` e mantém o registro com maior `updated_at`.
- O checkpoint é implícito no estado persistido da Silver; a gravação é feita por substituição atômica de arquivo.
- A implementação local reescreve a Silver completa a cada execução e não suporta escritores concorrentes.
- Bronze guarda o conteúdo bruto e metadados de ingestão; a quarentena é separada por lote.
- Não há transação distribuída, schema registry, catálogo, lineage externo, streaming ou benchmark de escala.

Esses limites são intencionais: primeiro validar semântica e repetibilidade; depois medir e decidir quais componentes distribuídos são necessários.

## Estrutura

```text
.
├── data/input/events.csv
├── docs/
│   ├── architecture.md
│   └── decisions/
│       ├── 0001-batch-first.md
│       └── 0002-local-reference-implementation.md
├── src/pipeline.py
├── tests/test_pipeline.py
├── .github/workflows/ci.yml
├── pyproject.toml
└── README.md
```

## Próximas evoluções orientadas por evidência

1. Formalizar contrato versionado e política de schema evolution.
2. Persistir estado/checkpoint separado e testar recuperação após falha em cada etapa.
3. Medir tempo e memória com volumes crescentes.
4. Avaliar Spark quando o processamento local deixar de atender aos limites medidos.
5. Introduzir orquestração quando houver múltiplos jobs, dependências e janelas.
6. Considerar mensageria somente diante de requisito real de latência e múltiplos consumidores.

## Referências

- [Python — csv](https://docs.python.org/3/library/csv.html)
- [Python — decimal](https://docs.python.org/3/library/decimal.html)
- [Apache Spark](https://spark.apache.org/docs/latest/)
- [Apache Airflow](https://airflow.apache.org/docs/)
- [Apache Kafka](https://kafka.apache.org/documentation/)
- [Delta Lake](https://docs.delta.io/)
