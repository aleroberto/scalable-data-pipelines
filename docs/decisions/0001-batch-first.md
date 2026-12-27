# ADR 0001 — Começar com batch e evoluir por necessidade

- **Status:** Proposto
- **Contexto:** a arquitetura de referência contempla fontes periódicas e eventos, mas não há requisito de latência ou volume medido que justifique começar com streaming.
- **Decisão:** iniciar o PoC com ingestão batch por janela, preservando um envelope de metadados que permita incorporar eventos posteriormente.
- **Consequências positivas:** menor complexidade operacional, execução reproduzível, backfill mais simples e validação mais rápida de contratos.
- **Trade-offs:** latência maior que streaming e necessidade de definir frequência e janela de atualização.
- **Revisitar quando:** um requisito de negócio mensurável exigir latência inferior ao intervalo batch, ou quando múltiplos consumidores precisarem de eventos duráveis.
