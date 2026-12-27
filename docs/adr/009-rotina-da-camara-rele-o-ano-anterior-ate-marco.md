# ADR 009: a rotina diária de gastos da Câmara relê o ano anterior de janeiro a março

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-26 |
| **Onde** | `backend/app/workers/sync_gastos.py` (`_anos_a_reler`, `_sincronizar_anos`), `backend/tests/test_gastos_ano_anterior.py` |

## Contexto

A rotina diária pedia à Câmara só os gastos do ano corrente. O deputado tem até 90 dias depois da despesa
para apresentar a nota, então parte dos gastos de novembro e dezembro só aparece na API no ano seguinte.
Com a rotina olhando só o ano novo, essas notas nunca entravam, e a Câmara também corrige lançamentos de
um ano depois que ele fecha. A banca de 26/12/2026 comparou o banco com a fonte e achou totais de anos
fechados diferentes. A virada para 2027 repetiria o problema com 2026.

## Decisão

De 1º de janeiro a 31 de março, a rotina diária (a tarefa do Celery e o job em lotes do painel) relê o ano
anterior e o corrente; no resto do ano, só o corrente. Cada ano roda inteiro: se um termina com problema, o
outro roda mesmo assim, e o primeiro erro sobe no fim para a execução não ficar marcada como "ok".

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Reler o ano anterior o ano inteiro | Dobra as consultas à Câmara (uma por deputado e por ano) todos os dias para pegar correções raras depois do prazo das notas. |
| Reler todos os anos do mandato, como no Senado | No Senado cada ano é um arquivo só; na Câmara são centenas de consultas paginadas por ano. |
| Rodar o job de correção à mão em janeiro | Depende de alguém lembrar; foi o que faltou em 2026. |
| Só as primeiras semanas de janeiro | Não cobre os 90 dias de prazo da nota de dezembro. |

## Consequências

- De janeiro a março a rotina faz o dobro de consultas à Câmara e leva cerca do dobro do tempo.
- A releitura cobre só quem é deputado hoje: ex-deputado continua dependendo do job de correção por ano.
  Desde 27/12/2026 ela inclui também quem saiu há até 90 dias ([ADR 011](011-troca-de-legislatura.md)).
- Não corrige sozinha o que já ficou para trás: 2025 precisa de uma rodada do job de correção
  (`_corrigir_sinal_gastos_camara(2025)`), que é um comando em produção e depende do sim do André.
- As travas da carga (queda suspeita, dados inconsistentes) valem para o ano anterior do mesmo jeito.

## Revisitar quando

A Câmara mudar o prazo das notas, ou uma comparação com a fonte depois de março mostrar que ainda entram
lançamentos do ano anterior.
