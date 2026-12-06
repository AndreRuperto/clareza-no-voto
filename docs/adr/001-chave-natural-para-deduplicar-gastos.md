# ADR 001: Chave natural para deduplicar gastos da cota

> **Substituída.** A API da Câmara manda `codDocumento`, `codLote` e `parcela`, e a chave abaixo juntava
> 7% dos lançamentos reais. Ver [ADR 005](005-gastos-identificados-pelo-lancamento-da-camara.md).

| | |
|---|---|
| **Status** | Substituída por [ADR 005](005-gastos-identificados-pelo-lancamento-da-camara.md) em 2026-12-06 |
| **Data** | 2026-03-27 |
| **Onde** | `backend/app/models/gasto.py` (`uq_gasto_politico_data_valor_cnpj`), `backend/app/workers/sync_gastos.py` (`_chave`) |

## Contexto

A sincronização de gastos roda todo dia e busca de novo o ano inteiro de cada deputado, porque a Câmara
publica e corrige despesas com atraso. Sem uma chave, cada rodada inseria as mesmas despesas outra vez, e
os totais da ficha e dos rankings cresciam a cada dia.

A importação não guarda um identificador do lançamento vindo da Câmara, e um mesmo documento pode
gerar mais de um lançamento (uma nota e a compensação dela). O que toda despesa tem é parlamentar, data do
documento, valor e CNPJ/CPF do fornecedor.

## Decisão

- Restrição única no banco: `(politico_id, data, valor, cnpj_fornecedor)`.
- No código, a mesma chave com o valor arredondado em 2 casas (`_chave`), para não depender da
  comparação de `float`.
- Antes de gravar, o job carrega as chaves que já existem no período e só insere o que falta. A
  restrição no banco é a última barreira, não o fluxo normal.
- O mapa de chaves cobre também o ano anterior e o seguinte: a API filtra pelo ano da despesa, mas a data
  gravada é a do documento, e uma nota de dezembro pode sair no ano seguinte (PR #39).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Apagar o ano e reimportar tudo | Janela em que a ficha mostra zero, e `flag_atipico` teria de ser recalculado a cada rodada. |
| Usar `urlDocumento` como chave | Não separa a nota da compensação do mesmo documento; não foi conferido se vem em todos os lançamentos. |
| Hash da linha inteira da API | Qualquer campo corrigido pela Câmara (nome do fornecedor, categoria) vira uma linha nova duplicada. |

## Consequências

- Rodar o job de novo não duplica nada: a sincronização pode ser repetida a qualquer hora.
- Duas despesas reais idênticas (mesmo dia, mesmo fornecedor, mesmo valor) viram uma só. É raro na cota,
  e o erro fica para menos, nunca para mais.
- O valor faz parte da chave. Por isso a correção de sinal da [ADR 002](002-valor-do-gasto-pelo-documento-menos-glosa.md)
  precisa procurar também a chave com o valor invertido, senão gravaria uma cópia positiva ao lado da negativa.

## Revisitar quando

A Câmara publicar um identificador único por lançamento, ou aparecer um caso real de duas despesas
idênticas no mesmo dia que precisem ser contadas separadas.
