# Posses de janeiro de 2027 — checklist e virada estadual

Auditoria de 31/12/2026; decisões de André em 01/01/2027. Posses: presidente em
05/01/2027, governadores e deputados distritais em 06/01/2027, deputados
estaduais (e federais/senadores) em 01/02/2027.

## Decisões (01/01/2027)

1. **Presidente NÃO vira cargo do sistema nesta virada.** A posse de 05/01 não
   muda ficha nenhuma; ficha de presidente é funcionalidade nova, com desenho
   próprio (fontes, o que medir), para depois da virada estadual.
2. **Quem sai vira `ex-governador` / `ex-deputado-estadual` /
   `ex-deputado-distrital`**, preservando a ficha e o histórico. Nada é
   arquivado/ocultado.
3. **Importação de 2026 manual e supervisionada**, nunca job agendado. Só
   depois que a primeira virada rodar limpa se avalia automatizar.

## O que o PR da virada faz

- `sync_eleitos_tse` aceita `ano=2026` com os códigos `CD_ELEICAO` lidos do
  `consulta_cand_2026.zip` real em 01/01/2027: **6259** (1º turno) e **6260**
  (2º turno) das Eleições Gerais Estaduais — 27 governadores e 1.059 deputados
  estaduais/distritais eleitos no arquivo. A eleição federal (6257/6258) fica
  fora: presidente não importa.
- **Trava de posse por cargo**: governador e deputado distrital só importam a
  partir de 06/01/2027, deputado estadual só a partir de 01/02/2027. Antes
  disso, só `dry_run=True`. Resultado eleitoral não é posse.
- **Casamento de pessoa** para reeleito não duplicar ficha, nesta ordem:
  `SQ_CANDIDATO` (rerun), CPF (quando a ficha já tem) e nome civil + data de
  nascimento + UF, só se único e sem CPF conflitante. Ambíguo cria ficha nova
  e acusa no log, para revisão manual. O CPF do TSE é gravado na ficha para a
  próxima virada casar direto.
- Na importação de 2026, cargo e datas do novo mandato **sobrescrevem** os do
  mandato anterior e o SQ novo passa a identificar a mesma ficha. Mandatos:
  governador/distrital 06/01/2027–05/01/2031, deputado estadual
  01/02/2027–31/01/2031.
- **Virada completa** (sem `uf` e sem `limit`, por cargo): quem estava no cargo
  e não está entre os eleitos vira `ex-*`. Importação parcial (UF/limite) não
  aposenta ninguém. Se o arquivo vier com eleitos abaixo do mínimo esperado
  (27 governadores, 24 distritais, 1.035 estaduais), nada é importado.
- API (`Literal Cargo`) e frontend (`cargos.ts`) conhecem os cargos `ex-*`.
- O guardrail do PR #125 segue valendo: se a importação não rodar, a rotina
  diária acusa mandato vencido em vez de a ficha vencer em silêncio.

## Execução manual (supervisionada)

Pré-requisito: este PR mergeado e deploy feito. Em cada data, primeiro
`dry_run` e conferência dos números, depois a importação de verdade, e por fim
conferência das fichas contra o TSE. Fonte atrasada/divergente é pendência
reportada pelo nome, nunca posse confirmada na base.

1. **05/01 (presidente)**: só conferência de que nada quebrou. Nenhuma ficha muda.
2. **06/01 (governadores + distritais)**: importar `ano=2026`,
   `cargos=["governador", "deputado_distrital"]`. Esperado: 27 governadores e
   24 distritais em exercício; quem saiu vira `ex-governador`/
   `ex-deputado-distrital`. Deputado estadual **não** importa neste dia (posse
   em 01/02) — a trava recusa.
3. **01/02 (deputados estaduais)**: importar `ano=2026`,
   `cargos=["deputado_estadual"]`. Esperado: 1.035 em exercício; quem saiu vira
   `ex-deputado-estadual`.

Rerun é idempotente (casa pelo SQ novo). Se algum casamento cair em ambiguidade
(log "casamento ambíguo"), resolver a ficha duplicada manualmente antes de
considerar a virada fechada.

## Fora desta virada

- Ficha de presidente (funcionalidade nova).
- Automatizar a importação na rotina diária.
- Permanência no cargo depois da posse (renúncia, cassação, afastamento): o
  TSE registra resultado eleitoral, não exercício; exige fontes legislativas.
