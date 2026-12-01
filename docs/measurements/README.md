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

| Ano | Antes ([07h28 UTC](2026-12-01-0728-antes-da-correcao.json)) | Depois |
|---|---|---|
| 2023 | 39 de 40 · mediana R$ 455.520 | a medir |
| 2024 | 25 de 40 · mediana R$ 516.715 | a medir |
| 2025 | 4 de 40 · mediana R$ 556.031 | a medir |
| 2026 | 40 de 40 · mediana R$ 386.549 | a medir |
| Gastos no banco | 602.067 | a medir |
| Ficha de gastos | p50 458 ms · p95 560 ms | a medir |

"39 de 40" = deputados da amostra com o ano completo. A mediana é do total anual entre esses deputados. Nenhum total
anual negativo na amostra. A medição "antes" foi feita com a #45 já rodando, ainda nos lotes de 2023; 2024 e 2025 não
tinham sido tocados.
