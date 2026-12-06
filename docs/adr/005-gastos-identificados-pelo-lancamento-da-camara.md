# ADR 005: Gastos da Câmara identificados pelo lançamento, não pela chave natural

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-06 |
| **Onde** | `backend/app/models/gasto.py` (`uq_gasto_politico_lancamento`), `backend/app/workers/sync_gastos.py` (`ids_lancamento`, `_gravar_gastos`), migração `e5f6a7b8c9d0`, `backend/tests/test_gastos_lancamento.py` |
| **Substitui** | [ADR 001](001-chave-natural-para-deduplicar-gastos.md) |

## Contexto

A [ADR 001](001-chave-natural-para-deduplicar-gastos.md) deduplicava pela chave `(politico, data, valor,
cnpj)` porque a importação não guardava um identificador do lançamento. A premissa caiu: a API da Câmara
manda `codDocumento`, `codLote`, `parcela` e `numDocumento` em cada despesa.

A chave natural juntava despesas reais diferentes. Carlos Gomes (id 75) tinha total de 2024 de
−R$ 2.826 aqui contra R$ 6,40 na Câmara: três passagens iguais de R$ 1.469,95 no mesmo dia viravam uma.
Numa amostra de 9 deputados em 2024 (2.608 lançamentos, conferida em 06/12/2026):

| Chave | Lançamentos que ela junta |
|---|---|
| `(data, valor, cnpj)` (ADR 001) | 191 (7%) |
| `(codDocumento, parcela)` | 271 |
| `(codDocumento, parcela, data, valorDocumento)` | 35 |
| `(codDocumento, parcela, numDocumento, data, valorDocumento, mês)` | 1 |

`codDocumento` + `parcela` sozinhos não bastam: a compensação de uma passagem sai com o mesmo código do
bilhete (295982: +R$ 1.555,02 e −R$ 1.480,07), e há lançamentos com código 0. Mesmo a chave mais longa
deixou um par idêntico em tudo (deputado 221328, duas compensações de −R$ 1.367,51 em 26/03/2024), que a
Câmara soma duas vezes.

## Decisão

- Guardar `cod_documento`, `cod_lote`, `parcela`, `num_documento` e `ano_competencia` em `gastos`.
- `id_lancamento` = SHA-1 de tudo o que a Câmara publica para o lançamento (códigos, número, data,
  valores, competência, fornecedor, tipo) + `:n`, a ocorrência daquele conteúdo na resposta. Lançamentos
  idênticos contam separados; como são iguais, não importa qual leva qual número, e o id não muda entre
  rodadas.
- Restrição única `(politico_id, id_lancamento)`; a restrição antiga sai. Gastos do Senado ficam com
  `id_lancamento` nulo (o Senado continua com a própria deduplicação).
- `valor` vira `Numeric(12,2)` no banco (centavos exatos); no Python segue `float`
  (`asdecimal=False`) para não misturar `Decimal` com `float` nas contas.
- O reprocesso de um parlamentar num ano acontece numa transação só: atualiza no lugar o que já existe
  (mantém `flag_atipico`), insere o que falta e apaga o que a Câmara deixou de publicar naquele ano de
  competência. Quem lê a ficha vê o antes ou o depois, nunca zero.
- Linhas gravadas antes da migração (sem id) são adotadas pela chave antiga, ou pela chave com o sinal
  invertido (correção da [ADR 002](002-valor-do-gasto-pelo-documento-menos-glosa.md)), no primeiro
  reprocesso de cada ano.
- Despesa sem data do documento (telefonia) entra com o primeiro dia do mês de competência, em vez de
  ser descartada.
- O banco recusar a gravação de um parlamentar faz o job terminar com falha (`GravacaoFalhou`), depois
  de gravar os outros.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Chave `(codDocumento, parcela)` | Junta 271 de 2.608 lançamentos na amostra: pior que a chave antiga. |
| Colunas da chave longa como restrição única | Campos nulos não entram na restrição no Postgres, e o par idêntico real ainda colidiria. |
| Apagar o ano e reimportar | Janela com a ficha zerada e `flag_atipico` perdido a cada rodada. |
| Hash sem o número da ocorrência | Lançamentos idênticos reais virariam um só, que é o defeito que motivou a troca. |

## Consequências

- Os totais da ficha e dos rankings passam a bater com a Câmara, inclusive com despesas repetidas.
- Se a Câmara corrigir o valor ou a data de um lançamento, o id muda: a linha antiga sai e a nova entra,
  e a marcação `flag_atipico` daquela linha precisa ser recalculada.
- Até o job "Corrigir sinal dos gastos da Câmara" rodar de novo para 2023 a 2026, as linhas antigas
  seguem sem id e os lançamentos repetidos que a chave antiga juntou continuam faltando.
- Duas rodadas ao mesmo tempo para o mesmo parlamentar e ano ainda podem colidir; a restrição única
  segura e a segunda termina com falha visível.

## Revisitar quando

A Câmara publicar um identificador único por lançamento (o `codDocumento` não é), ou um reprocesso
mostrar lançamentos com o mesmo conteúdo em ordem diferente entre rodadas.
