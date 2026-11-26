# ADR 002: Valor do gasto = documento − glosa, não `valorLiquido`

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-11-17 |
| **Onde** | `backend/app/workers/sync_gastos.py` (`valor_gasto`, `_gravar_gastos`, `_corrigir_sinal_gastos_camara`), `backend/tests/test_gastos_sinal.py`, PRs #32 e #39 |

## Contexto

O ranking de gastos mostrava **469 de 638 parlamentares com gasto total negativo**. A importação lia o
campo `valorLiquido` da API de dados abertos da Câmara, que vem com o sinal trocado em boa parte das
despesas: uma nota de R$ 589 sem glosa aparece como −589.

Conferindo as linhas, o módulo de `valorLiquido` sempre bate com `valorDocumento − valorGlosa`. O
documento só é negativo de verdade num caso: compensação de bilhete aéreo.

Os dados já gravados estavam errados de 2023 em diante, inclusive de ex-deputados, e o mesmo parlamentar
pode ter gastos do Senado na mesma tabela.

## Decisão

- `valor_gasto()` calcula `valorDocumento − valorGlosa`. Só usa `valorLiquido` quando o documento não vem.
- A sincronização diária corrige no lugar: se a chave com o valor invertido existe no banco e não existe
  na Câmara, a linha é atualizada, em vez de ganhar uma cópia positiva ao lado.
- Um job no painel (`/admin/sincronizacao`), "Corrigir sinal dos gastos da Câmara", refaz de 2023 até hoje.
  Ele só toca linhas que batem com um lançamento da Câmara, então gastos do Senado ficam como estão.
- O job é idempotente: rodar duas vezes dá o mesmo resultado.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| `abs(valorLiquido)` | Apaga as compensações de bilhete, que são negativas de verdade, e inflaria o total. |
| Inverter no banco tudo que é negativo | Mesmo problema, e mexeria nos gastos do Senado, que vêm de outra fonte. |
| Apagar os gastos da Câmara e reimportar | Janela com fichas vazias em produção e perda de `flag_atipico`. |

## Consequências

- Medido em produção em 24/11/2026: nenhum deputado com total negativo; numa amostra de 40 deputados,
  2 dos 160 totais anuais ainda negativos (antes, 469 de 638 parlamentares).
- Testes de regressão fixam os casos que quebraram: nota sem glosa, glosa parcial, compensação legítima
  no mesmo dia (os dois lançamentos ficam), nota do ano anterior que não pode duplicar nem gerar
  `UniqueViolation` (PR #39) e ex-deputados.
- A fonte oficial pode estar errada, e o site precisa conferir: totais negativos viraram um sinal de
  alerta de qualidade de dados, não um número a exibir.
- Pendente: 2024 e 2025 ainda estão incompletos em produção, porque o job não terminou de rodar
  (ver `PROXIMOS_PASSOS.md`).

## Revisitar quando

A Câmara corrigir o sinal de `valorLiquido` na API, ou aparecer outro tipo de despesa negativa legítima
além da compensação de bilhete.
