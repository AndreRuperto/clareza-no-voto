# ADR 003: Mediana e percentil dos pares, sem nota composta

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-11-05 |
| **Onde** | `backend/app/services/indicadores_mandato_service.py` (`comparar`), `frontend/src/components/indicadores-mandato.tsx`, `/rankings`, [plano](../plans/2026-11-05-indicadores-parlamentar.md) |

## Contexto

A ficha mostrava números soltos ("98% de presença", "R$ 400 mil de cota") e quem lê não tem como saber se
isso é muito ou pouco. A saída comum é dar uma nota de 0 a 10 ao parlamentar.

Uma nota composta embute pesos (quanto vale presença contra fidelidade ao partido?), e pesos são opinião.
Os dados também são assimétricos: poucos parlamentares gastam muito mais que o resto da cota, e alguns têm
pouquíssimas sessões no período (suplentes, quem assumiu há pouco).

## Decisão

- Cada indicador mostra o valor bruto, a **mediana** dos pares (mesma Casa, mesmo período) e o
  **percentil**: a fração de pares com valor estritamente menor.
- Os rankings mostram a mediana e a faixa do percentil 25 ao 75.
- Não existe nota composta nem cor de "bom" ou "ruim": estar acima da mediana é posição, não mérito.
  Gastar menos da cota nem sempre é melhor.
- Com poucos registros (menos de 10 sessões ou 10 votos orientados), o indicador fica `insuficiente` e
  não ganha percentil. Sem fonte (por exemplo, o Senado não publica orientação de bancada), fica
  `indisponivel`.

- (29/12/2026) Quem não tem dado fica fora da mediana e nunca conta como zero. A ficha e os rankings mostram quantos
  ficaram de fora. Zero que vem da fonte continua valendo zero.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Nota de 0 a 10 | Os pesos são opinião editorial e escondem o dado. |
| Média dos pares | Puxada pelos poucos que gastam muito; a maioria ficaria "abaixo da média". |
| Desvio-padrão / z-score | Pressupõe distribuição simétrica e é difícil de explicar a quem não é da área. |
| Calcular percentil com qualquer volume | Um suplente com 2 sessões vira "0% de presença" e cai no fim do ranking. |

## Consequências

- O site não diz quem é bom: mostra onde cada um está entre os colegas. Isso protege contra acusação de
  viés, importante num site sobre política.
- Três estados (`ok`, `insuficiente`, `indisponivel`) aparecem sempre com ícone e palavra, nunca só cor.
- Os mínimos (`MIN_SESSOES`, `MIN_VOTOS_ORIENTADOS`) são escolha de projeto e ficam como constantes no
  serviço, testadas em `test_indicadores_mandato.py`.

## Revisitar quando

Houver uma métrica com escala comum entre Casas que justifique comparar Câmara e Senado juntos, ou um
indicador cujo sentido seja inequívoco (por exemplo, condenação), que poderia ganhar destaque próprio.
