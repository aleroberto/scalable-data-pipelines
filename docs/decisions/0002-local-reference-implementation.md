# ADR 0002 — Implementar primeiro um pipeline batch local

- **Status:** Aceito
- **Contexto:** a arquitetura precisava sair do nível exclusivamente conceitual para permitir validação de comportamento, reexecução e qualidade sem depender de serviços cloud.
- **Decisão:** implementar uma referência local em Python, sem dependências de runtime, usando CSV sintético e arquivos JSONL/CSV. A execução demonstra Bronze imutável por hash do lote, normalização e validação em Silver, quarentena por lote, merge incremental por chave e timestamp, e agregação Gold.
- **Consequências positivas:** execução reproduzível, baixo custo de entrada, testes automatizados e comportamento observável no próprio repositório.
- **Limites:** não é uma implementação distribuída; não usa Spark, Airflow, Kafka, catálogo externo nem storage transacional. O merge de Silver reescreve o arquivo completo e não oferece concorrência entre processos. O hash do arquivo identifica o lote pelo conteúdo, não substitui um identificador de negócio.
- **Evolução:** medir limites do processamento local; só então introduzir Spark e orquestração, preservando os contratos e testes.
