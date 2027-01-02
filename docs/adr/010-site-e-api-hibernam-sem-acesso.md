# ADR 010: Site e API hibernam quando ninguém acessa

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-27 |
| **Onde** | `.railway/railway.ts`, `frontend/public/robots.txt` e `/robots.txt` em `backend/app/main.py` |

## Contexto

O Railway cobra a memória reservada mesmo sem visita. Site e API custavam cerca de US$ 1,80 por mês ligados o
tempo todo, com 5 visitantes de navegador em 7 dias. Quase todo o resto do acesso era o `meta-webindexer`: mais de
14 mil pedidos em 24 horas (26 e 27/12/2026), em cerca de 9 dessas horas. Todo pedido acorda o serviço.

## Decisão

- Site e API hibernam sem tráfego (`sleepApplication`).
- O `robots.txt` dos dois pede ao `meta-webindexer` que não entre. Os demais robôs seguem liberados, inclusive o
  `facebookexternalhit`, que faz a prévia de link no WhatsApp e no Facebook.
- (Desde 02/01/2027 o worker é um Cron: [ADR 014](014-rotina-diaria-por-cron.md).) Celery Worker, Postgres e Redis continuam ligados: a rotina diária é conferida de hora em hora pelo worker
  ([ADR 004](004-celery-beat-dentro-do-worker.md)).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Responder 403 ao robô | O pedido recusado também acorda o serviço. No DataBola, com `robots.txt` e 403, não chegou mais nenhum pedido dele. |
| Hibernar só o site | As páginas buscam os dados na API; a economia cairia para menos da metade. |
| Deixar tudo ligado | Paga memória parada na maior parte do dia. |

## Consequências

- A primeira visita depois de um tempo parado espera o site e a API subirem.
- O agendador de dentro da API para enquanto ela dorme. Se o worker cair, a rotina só roda quando alguém acessar.
- O `robots.txt` é um pedido: um robô que o ignore volta a manter o serviço acordado.

## Revisitar quando

A espera da primeira visita atrapalhar quem avalia o projeto, ou o acesso real crescer a ponto de o site quase não
dormir.
