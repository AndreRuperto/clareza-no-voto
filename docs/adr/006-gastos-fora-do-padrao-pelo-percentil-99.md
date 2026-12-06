# ADR 006: Gasto fora do padrão = entre as 1% maiores da categoria, na mesma Casa e no mesmo ano

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-06 |
| **Onde** | `backend/app/services/gastos_atipicos.py`, `sync_jobs.py` (rotina diária e reprocesso), indicador "Gastos fora do padrão" |

## Contexto

A coluna `gastos.flag_atipico` e o indicador "Gastos fora do padrão" da ficha existiam desde o MVP, mas nenhum código
preenchia a coluna. Em 06/12/2026 ela estava falsa em todos os 937 mil gastos de produção, e a ficha dizia "Nenhuma
despesa fora do padrão" para todo mundo. O texto da ficha já prometia "valor muito acima do usual para a categoria".

## Decisão

Uma despesa é fora do padrão quando o valor dela passa de 99% das despesas do mesmo grupo: mesma Casa (Câmara ou
Senado), mesma categoria e mesmo ano. O ano é o de competência informado pela fonte (na falta dele, o da data):
no Senado, a data do documento às vezes vem digitada errada (0202-02-24, 1965-10-19), e a despesa iria parar
num grupo que não existe.

- Só valores positivos (compensações de passagem ficam de fora) e grupos com pelo menos 100 despesas.
- `percent_rank` (posto/(n−1)) maior que 0,99. Empates têm o mesmo posto: um valor fixo repetido no topo, como o teto
  do auxílio-moradia, não é marcado.
- Recalculado do zero no fim da carga de gastos (rotina diária) e do reprocesso, numa transação; o limite de cada
  grupo muda quando entram despesas novas.
- "Fora do padrão" quer dizer "vale a pena abrir primeiro", não irregular.

Medido em produção em 06/12/2026, só leitura: 8.728 despesas marcadas (R$ 86,5 milhões, 631 parlamentares), todas de
2023 em diante (os anos anteriores não têm grupos com 100 despesas). A consulta leva 3,3 s.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Q3 + 3 × IQR por grupo | Marca 27.303 (3%), concentrado onde a distribuição é espalhada: em combustível o limite fica em R$ 673 e marca 8 mil abastecimentos comuns. |
| Valor acima de N vezes a mediana | Depende do N escolhido e não se ajusta a categorias de valor alto e homogêneo (locação de veículos). |
| Comparar só com o próprio parlamentar | Quem gasta sempre alto nunca aparece. |
| Limite fixo em reais por categoria | Precisa de manutenção à mão e envelhece com a inflação. |

## Consequências

- O indicador passa a contar algo real e a comparação com os colegas faz sentido.
- Por construção, cerca de 1% das despesas de cada grupo é marcado todo ano: o número diz quem concentra as maiores,
  não quantas são suspeitas.
- A marcação de uma despesa pode mudar de um dia para outro quando o grupo muda; ela não é registro histórico.

## Revisitar quando

Quem usa a ficha pedir uma marcação com motivo (ex.: fornecedor ligado ao parlamentar, nota repetida), ou se o 1%
fixo marcar despesas que ninguém considera atípicas numa categoria inteira.
