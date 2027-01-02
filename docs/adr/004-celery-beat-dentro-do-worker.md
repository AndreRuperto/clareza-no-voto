# ADR 004: Agendador do Celery dentro do worker

| | |
|---|---|
| **Status** | Substituída por [ADR 014](014-rotina-diaria-por-cron.md) |
| **Data** | 2026-11-19 |
| **Onde** | `backend/app/workers/celery_app.py` (`beat_schedule`), `backend/app/main.py` (`lifespan`), `backend/app/services/sync_jobs.py` (`agendador`, `registrar`, `rotina_devida`), configuração do worker no Railway, PR #47 |

## Contexto

O agendador do Celery (beat) rodava como um serviço próprio no Railway, sempre ligado, gastando cerca de
**74 MB** de memória. Ele só dispara duas coisas:

- de hora em hora, `rotina_se_devida`, que roda a rotina diária de coleta se ela estiver devida;
- uma vez por semana, os indicadores do IBGE.

A API já tinha um agendador próprio: um laço no `lifespan` do FastAPI que, a cada 15 minutos, faz a mesma
conferência (`SYNC_AGENDADOR`, ligado por padrão). No Railway, memória ligada o tempo todo é o que mais pesa
na conta de um projeto pessoal.

## Decisão

- O worker roda o agendador junto, com `celery worker -B`. O serviço de beat foi removido.
- O comando de produção fica na configuração do serviço no Railway.
- O worker passa a ter **uma réplica só**.
- Continuam dois agendadores para a rotina diária (beat e API), de propósito: se um cair, o outro dispara.
  Quem impede a rotina de rodar duas vezes é o banco, não o agendador:
  - `rotina_devida()` só diz "sim" se nenhuma rotina (nem um "Rodar tudo") começou nas últimas 24 h;
  - `registrar()` recusa com `JaEmAndamento` se o job já está na fila ou rodando, e grava a execução em
    `sync_executions`, que o painel `/admin/sincronizacao` mostra.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Manter o beat separado | Cerca de 74 MB ligados o tempo todo para duas tarefas agendadas. |
| Deixar só o agendador da API | A tarefa semanal do IBGE roda no worker; e um agendador só não tem quem o substitua se cair. |
| Cron do Railway chamando um endpoint | Mais um serviço e mais uma rota para proteger, para trocar duas linhas de agenda. |

## Consequências

- Um serviço a menos no Railway e menos memória paga.
- Com `-B`, duas réplicas do worker disparariam a tarefa semanal duas vezes. O worker não pode escalar
  horizontalmente sem antes separar o beat de novo.
- Se o worker reiniciar na hora do disparo, a tarefa pode se perder ou repetir. As duas toleram isso: a
  rotina é conferida de novo na hora seguinte, e os jobs de coleta não duplicam dados
  ([ADR 001](001-chave-natural-para-deduplicar-gastos.md)).
- ~~Limite conhecido: `registrar()` confere e depois insere, sem trava.~~ Resolvido em 01/12/2026: o índice único
  parcial `uq_sync_execucao_ativa_por_job` (migração `d4e9a1c7b2f0`) deixa só uma execução `na_fila` ou
  `executando` por job do painel. Se a API e o beat conferirem no mesmo instante, o banco recusa o segundo
  insert, e `registrar()` responde `JaEmAndamento`. As linhas de auditoria das tarefas do Celery
  (`origin = 'celery'`) ficam fora do índice.

## Revisitar quando

O worker precisar de mais de uma réplica, uma tarefa agendada deixar de ser idempotente, ou aparecer no
painel uma rotina diária duplicada. Nesse caso, trocar a conferência por uma trava no banco (índice único
parcial em `sync_executions` para status ativos, ou `pg_advisory_lock`).
