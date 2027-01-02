# ADR 014: Rotina diária por Cron do Railway, sem worker ligado

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2027-01-02 |
| **Onde** | `backend/app/services/sync_jobs.py` (`rodar_agendados`, `agendador`), `backend/app/api/routes/sync.py`, serviço Celery Worker no Railway |

## Contexto

O worker do Celery ficava ligado o dia todo para conferir, uma vez por hora, se a rotina diária estava devida. A rotina
leva cerca de 42 minutos por dia. Entre 28/12/2026 e 02/01/2027 ele custou US$ 0,22, o que dá cerca de US$ 1,40 por mês,
37% do gasto do projeto. A agenda semanal do IBGE ainda recomeçava a contar a cada publicação, porque ficava em `/tmp`.

## Decisão

- O serviço vira um Cron do Railway, de hora em hora: `python -m app.services.sync_jobs agendados`. Ele roda a rotina diária
  e os indicadores do IBGE (a cada 7 dias) só quando estão devidos, e termina.
- Quem diz se está devido é o banco (`sync_executions`), como no [ADR 004](004-celery-beat-dentro-do-worker.md).
- A API continua de reserva, mas só assume a rotina com 3 horas de atraso.
- Os botões do painel passam a rodar na própria API, pelo caminho que já existia para quando não há worker.
- O código do Celery fica: o `npm run dev` ainda usa o worker.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Manter o worker ligado | Paga memória 24 h por dia para trabalhar menos de uma. |
| Hibernar o worker | Ele consulta o Redis o tempo todo, então nunca dormiria. |
| Só o agendador da API | A API hiberna sem acesso ([ADR 010](010-site-e-api-hibernam-sem-acesso.md)) e a rotina dependeria de visita. |

## Consequências

- Um job pesado do painel usa a memória da API enquanto roda.
- `POST /sync/eleitos-tse` responde 503 sem worker, com o comando para rodar no servidor:
  `python -m app.workers.sync_eleitos_tse <ano>` (`--simular` não grava).
- O Railway pula a hora seguinte do Cron se a anterior ainda estiver rodando.
- O Redis continua ligado por causa do limite de tentativas de login.

## Revisitar quando

Um job do painel derrubar a API por memória, ou a coleta precisar rodar várias vezes por dia.
