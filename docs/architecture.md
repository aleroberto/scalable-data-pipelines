# Arquitetura e critérios de engenharia

## 1. Implementação de referência atual

O repositório contém uma implementação batch local em Python para validar o fluxo e algumas propriedades essenciais sem infraestrutura externa:

- **Entrada:** CSV com contrato explícito e dados sintéticos.
- **Bronze:** cópia bruta JSONL identificada pelo SHA-256 do conteúdo do arquivo.
- **Silver:** validação, normalização, deduplicação por `event_id` e merge pela maior versão de `updated_at`.
- **Quarentena:** registros inválidos com número da linha, motivo e payload original.
- **Gold:** agregação por data e status.

A implementação usa escrita atômica por arquivo e permite repetir o mesmo lote sem criar cópias Bronze ou duplicar a Silver. A Silver é reescrita integralmente; portanto, esta referência não é adequada para escrita concorrente nem para grandes volumes. O estado atual não equivale a um checkpoint transacional distribuído.

## 2. Ingestão e landing

Cada origem deve ter um adaptador próprio e produzir um envelope comum de execução: identificador da execução, origem lógica, instante de extração, janela dos dados, versão do contrato e localização do artefato bruto.

O dado bruto deve ser preservado antes de transformações destrutivas. Credenciais ficam em secret manager ou variáveis injetadas no runtime; nunca em arquivos versionados.

## 3. Contratos e qualidade

Validar estrutura e semântica em pontos diferentes:

- estrutura: colunas obrigatórias, tipos, campos extras e versão do schema;
- registro: nulos, domínio, formato, unicidade e consistência;
- negócio: regras entre entidades e períodos.

Falhas estruturais do arquivo devem interromper a execução. Falhas por registro podem ser encaminhadas para quarentena com motivo, origem e run ID. Na referência local, esse comportamento está implementado para campos e domínios definidos em `src/pipeline.py`.

## 4. Processamento e camadas

- **Bronze:** cópia rastreável do dado recebido, com metadados de ingestão.
- **Silver:** normalização, tipagem, deduplicação e aplicação de regras verificáveis.
- **Gold:** produtos orientados ao consumo, com granularidade e contrato documentados.

A promoção entre camadas deve ser explícita. Não usar o nome de uma camada como substituto de critérios de qualidade.

## 5. Estado, reexecução e incrementalidade

O checkpoint deve representar a última janela confirmada, não a última janela tentada. A gravação do dado e a atualização do checkpoint precisam ser coordenadas por transação ou protocolo recuperável. Quando não houver transação distribuída, projetar a operação para repetição segura.

Na implementação local, o hash do arquivo identifica o lote, a Bronze é imutável por conteúdo e a Silver mantém a versão mais recente por chave. Isso demonstra idempotência para o mesmo arquivo e merge incremental no escopo de um único processo. Não resolve concorrência, falhas entre múltiplos arquivos nem transação entre camadas.

## 6. Orquestração

O scheduler coordena dependências e estado; o motor de processamento executa transformações. Evitar colocar lógica de negócio complexa dentro de DAGs. Definir timeout, retries com backoff, limites de concorrência, alertas e política de backfill.

Ainda não há Airflow ou outro scheduler neste repositório.

## 7. Observabilidade

Cada execução deve permitir responder:

- O que foi processado e de qual origem?
- Qual janela foi lida?
- Quantos registros entraram, foram aceitos e rejeitados?
- Quanto tempo cada etapa levou?
- Qual foi a versão do código e do contrato?
- O destino foi confirmado?
- É seguro reexecutar?

A CLI atual imprime hash, contagens e caminhos de saída. Métricas históricas, tracing e alertas ainda são evolução futura.

## 8. Segurança e custo

Aplicar menor privilégio, segregação entre ambientes, criptografia em trânsito e repouso, retenção definida e mascaramento de dados sensíveis. Dimensionar Spark por benchmark e custo por unidade processada; não assumir que processamento distribuído é sempre mais barato ou rápido.

## 9. Critérios de aceite para evoluções

A implementação atual cobre repetição do mesmo lote, atualização por chave e quarentena de registros inválidos por testes automatizados. Evoluções futuras devem demonstrar, com testes e evidências:

1. falha e retomada sem perda silenciosa;
2. mudança de schema tratada conforme política;
3. concorrência controlada ou explicitamente bloqueada;
4. métricas de volume e duração;
5. backfill reproduzível;
6. resultado reproduzível a partir de instruções documentadas.
