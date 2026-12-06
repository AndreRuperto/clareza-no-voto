# Medições

Os números de produção citados no README saem de [`scripts/medir_producao.py`](../../scripts/medir_producao.py).
Cada rodada grava aqui o JSON bruto, com data, commit local, método e a amostra inteira (deputado a deputado).
Nada é editado à mão: para atualizar um número, rodar o script de novo e citar o arquivo novo.

```bash
python scripts/medir_producao.py --rotulo <nome-curto>
```

## Método

- **Fonte:** só endpoints públicos da API em produção (`/dados/resumo`, `/rankings/gastos`, `/politicos/{id}/gastos`).
- **Amostra:** 40 dos 513 deputados do ranking de gastos, ordenados pelo id, um a cada 12. É sempre a mesma enquanto o
  cadastro não muda, e não favorece quem gasta mais.
- **Ano completo:** pelo menos 20 lançamentos no ano, pela data do documento. Com menos que isso, são notas de dezembro
  que a Câmara lança no ano seguinte, não o ano em si.
- **Tempo:** uma chamada por deputado, em sequência, a partir de um PC em casa (inclui a rede até o Railway); p50 e p95.

## Gastos da Câmara: antes e depois da correção de 01/12/2026

A correção dos gastos (`gastos_sinal`) rodou uma vez em 17/11, antes do conserto do #39, e 35 dos 104 lotes falharam.
Nunca rodou de novo até 01/12 (execução #45).

| Ano | Antes ([07h28 UTC](2026-12-01-0728-antes-da-correcao.json)) | Depois ([08h38 UTC](2026-12-01-0838-depois-da-correcao.json)) |
|---|---|---|
| 2023 | 39 de 40 · mediana R$ 455.520 | 39 de 40 · mediana R$ 455.520 |
| 2024 | 25 de 40 · mediana R$ 516.715 | **39 de 40** · mediana R$ 502.246 |
| 2025 | 4 de 40 · mediana R$ 556.031 | **38 de 40** · mediana R$ 519.900 |
| 2026 | 40 de 40 · mediana R$ 386.549 | 40 de 40 · mediana R$ 404.234 |
| Gastos no banco | 602.067 | **867.454** |
| Ficha de gastos | p50 458 ms · p95 560 ms | p50 513 ms · p95 623 ms |

"39 de 40" = deputados da amostra com o ano completo. A mediana é do total anual entre esses deputados. Nenhum total
anual negativo na amostra antes. A medição "antes" foi feita com a #45 já rodando, ainda nos lotes de 2023; 2024 e 2025
não tinham sido tocados. A #45 terminou às 08h33 UTC: 104 de 104 passos, 265.677 registros, nenhum erro.

O que sobra na amostra depois:
- **Dr. Flávio** (id 148) só tem gastos em 2024 na própria Câmara: os anos vazios são de quando ele não estava no mandato.
- **Carlos Gomes** (id 75): a Câmara tem só 19 lançamentos em 2024 e 4 em 2025, então os anos incompletos vêm da fonte.
  Mas o total de 2024 sai **−R$ 2.826,31** aqui, contra R$ 6,40 na Câmara, com 17 lançamentos contra 19. Provável
  causa: dois lançamentos iguais (mesma data, valor e CNPJ) contados como um pela chave natural da
  [ADR 001](../adr/001-chave-natural-para-deduplicar-gastos.md). **Confirmado em 06/12/2026:** três passagens de
  R$ 1.469,95 no mesmo dia (03/12/2024) viravam uma. Corrigido no código pela
  [ADR 005](../adr/005-gastos-identificados-pelo-lancamento-da-camara.md); o número de produção só muda depois do
  reprocesso de 2024.
- A ficha de gastos ficou ~55 ms mais lenta no p50 com 44% mais lançamentos no banco.

## Comparação da ficha (fidelidade e alinhamento): 06/12/2026

A banca mediu de 4 a 7 s para a comparação aparecer na ficha em produção. O peso estava em `_alinhamento`: para
cada visita, todos os votos do mandato de todos os deputados vinham para o Python, duas vezes (partido e governo).
Agora a contagem sai do SQL (uma linha por deputado) e fica em cache em memória por período, com a chave mudando
quando entra voto ou orientação nova.

Medido com [`backend/scripts/medir_alinhamento.py`](../../backend/scripts/medir_alinhamento.py) num Postgres 16 local
(dados sintéticos: 513 deputados × 1.000 votações × 6 orientações = 513 mil votos), as duas funções juntas, 3 rodadas:

| Versão | 1ª visita | Visitas seguintes | Resultado |
|---|---|---|---|
| Antes (votos no Python) | 3,38 s | 3,01 s · 2,88 s | — |
| Depois (SQL + cache) | 1,52 s | 0,00 s · 0,00 s | idêntico ao de antes |

Ainda não medido em produção: depende do deploy deste PR.

## Gastos da Câmara depois do reprocesso de 06/12/2026

Reprocesso de 2023 a 2026 pelo lançamento da Câmara ([ADR 005](../adr/005-gastos-identificados-pelo-lancamento-da-camara.md)):
execução #52, 104 de 104 lotes sem erro, depois das correções do `codDocumento` em UUID (#57), da adoção de linhas com CNPJ
vazio e da retirada do que a Câmara não publica mais (#59 e #60: 2.592 duplicatas e 160 linhas sem par apagadas).

| Ano | Antes ([01/12](2026-12-01-0838-depois-da-correcao.json)) | Depois ([06/12](2026-12-06-2206-depois-do-reprocesso.json)) |
|---|---|---|
| 2023 | 39 de 40 · mediana R$ 455.520 | 39 de 40 · mediana R$ 473.169 |
| 2024 | 39 de 40 · mediana R$ 502.246 | **40 de 40** · mediana R$ 505.163 |
| 2025 | 38 de 40 · mediana R$ 519.900 | 38 de 40 · mediana R$ 538.843 |
| 2026 | 40 de 40 · mediana R$ 404.234 | 40 de 40 · mediana R$ 424.910 |
| Totais anuais negativos na amostra | 1 (Carlos Gomes, 2024) | **0** |
| Gastos no banco | 867.454 | 937.741 |
| Ficha de gastos | p50 513 ms · p95 623 ms | p50 302 ms · p95 353 ms |

As medianas sobem porque os lançamentos iguais que a chave antiga juntava voltaram a contar. Linhas da Câmara sem
`id_lancamento` desde 2023: 0. Conferidos contra a API da Câmara: Carlos Gomes 2024 (R$ 6,40, 19 lançamentos) e
Julia Zanatta 2026 (R$ 485.125,03, 619 lançamentos), iguais. O 2025 incompleto para 2 deputados vem da fonte (ver acima).
