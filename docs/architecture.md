# Arquitetura e critérios de engenharia

## 1. Ingestão e landing

Cada origem deve ter um adaptador próprio e produzir um envelope comum de execução: identificador da execução, origem lógica, instante de extração, janela dos dados, versão do contrato e localização do artefato bruto.

O dado bruto deve ser preservado antes de transformações destrutivas. Credenciais ficam em secret manager ou variáveis injetadas no runtime; nunca em arquivos versionados.

## 2. Contratos e qualidade

Validar estrutura e semântica em pontos diferentes:

- estrutura: colunas obrigatórias, tipos, campos extras e versão do schema;
- registro: nulos, domínio, formato, unicidade e consistência;
- negócio: regras entre entidades e períodos.

Falhas de contrato devem interromper ou isolar a partição afetada conforme criticidade. Falhas por registro podem ser encaminhadas para quarentena com motivo, origem e run ID.

## 3. Processamento e camadas

- **Bronze:** cópia rastreável do dado recebido, com metadados de ingestão.
- **Silver:** normalização, tipagem, deduplicação e aplicação de regras verificáveis.
- **Gold:** produtos orientados ao consumo, com granularidade e contrato documentados.

A promoção entre camadas deve ser explícita. Não usar o nome de uma camada como substituto de critérios de qualidade.

## 4. Estado, reexecução e incrementalidade

O checkpoint deve representar a última janela confirmada, não a última janela tentada. A gravação do dado e a atualização do checkpoint precisam ser coordenadas por transação ou protocolo recuperável. Quando não houver transação distribuída, projetar a operação para repetição segura.

## 5. Orquestração

O scheduler coordena dependências e estado; o motor de processamento executa transformações. Evitar colocar lógica de negócio complexa dentro de DAGs. Definir timeout, retries com backoff, limites de concorrência, alertas e política de backfill.

## 6. Observabilidade

Cada execução deve permitir responder:

- O que foi processado e de qual origem?
- Qual janela foi lida?
- Quantos registros entraram, foram aceitos e rejeitados?
- Quanto tempo cada etapa levou?
- Qual foi a versão do código e do contrato?
- O destino foi confirmado?
- É seguro reexecutar?

## 7. Segurança e custo

Aplicar menor privilégio, segregação entre ambientes, criptografia em trânsito e repouso, retenção definida e mascaramento de dados sensíveis. Dimensionar Spark por benchmark e custo por unidade processada; não assumir que processamento distribuído é sempre mais barato ou rápido.

## 8. Critérios de aceite de um PoC

Um PoC só deve ser considerado validado quando demonstrar, com dados sintéticos:

1. execução repetida sem duplicação;
2. falha e retomada sem perda silenciosa;
3. registro inválido rastreável;
4. mudança de schema tratada conforme política;
5. métricas de volume e duração;
6. resultado reproduzível a partir de instruções documentadas.
