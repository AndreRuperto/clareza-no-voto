# ADR 011: Na troca de legislatura, a ficha segue os registros da pessoa, não o cargo de hoje

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-27 |
| **Onde** | `backend/app/services/legislatura.py`, `indicadores_mandato_service.py`, `sync_jobs.py`, `backend/app/workers/` (`sync_gastos`, `sync_gastos_senado`, `sync_votacoes`, `sync_votacoes_senado`, `sync_emendas`), `frontend/src/lib/legislatura.ts` e `indicadores-mandato.tsx` |

## Contexto

Em 01/02/2027 começa a 58ª legislatura. O cadastro já calculava a troca, mas o resto do sistema usava o cargo de hoje
para tudo. Com a data simulada, no código antigo:

- a ficha de um reeleito passava a ter um mandato de um dia, com "poucos registros" no lugar da presença;
- a mediana de 2025 mudava (de 50% para 75%, com três deputados) só porque um colega virou ex-deputado;
- os gastos, votos e emendas dos últimos meses de quem saiu paravam de entrar;
- a rotina gravava os votos antes de atualizar o cadastro, e uma votação dada como completa não era relida: os votos
  de um deputado novo nas primeiras sessões se perdiam.

## Decisão

- "Mandato" na ficha é a legislatura mais recente em que a pessoa tem 10 sessões ou mais. Até lá, a tela mostra o
  mandato anterior e diz qual é. A API aceita também `legislatura:NN`.
- "Colega" é quem tem registro daquela Casa no período, em exercício hoje ou não. Quem não tem nenhuma presença no
  período fica fora da comparação dos outros.
- A rotina diária começa pelo cadastro. Nas primeiras semanas da legislatura, as votações dos primeiros 30 dias são
  relidas mesmo completas.
- Os gastos de quem deixou a Câmara são relidos por 90 dias depois do fim do mandato, o prazo da nota ([ADR 009](009-rotina-da-camara-rele-o-ano-anterior-ate-marco.md)).
  No Senado, gastos e votos de ex-senadores entram sempre, porque vêm no mesmo arquivo.
- As emendas de um ano incluem os deputados que saíram nele.
- "Mais faltas no plenário" saiu do painel: somava faltas de mandatos de tamanhos diferentes e das duas Casas.
- Falta de deputado não é mais dividida em "justificada" e "sem justificativa": a Câmara só publica quem esteve
  presente. No Senado a divisão continua, porque a fonte informa o motivo.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Trocar o mandato da ficha no dia 1º de fevereiro | Todo reeleito ficaria sem dados por semanas, e quem saiu, para sempre. |
| Criar uma tabela de mandatos por pessoa | É o modelo mais correto, mas pede migração e carga nova a um mês da troca. Os registros já trazem a data. |
| Reler os gastos de todo ex-deputado | São cerca de 740 pessoas (1.253 cadastros da Câmara menos 513), e quase nenhuma tem nota nova. |
| Trocar "Mais faltas" por percentual | É o que o ranking de presença já mostra, com a ressalva de cada Casa. |

## Consequências

- Durante algumas semanas, a ficha de um reeleito mostra o mandato 2023 a 2026, e a de um deputado novo diz que há
  poucos registros.
- De fevereiro a abril a rotina de gastos consulta também quem saiu, e leva mais tempo.
- A Câmara não informa o dia em que alguém se afasta no meio do mandato: esse ex-deputado é relido até 90 dias depois do fim
  da legislatura.
- A fidelidade ao partido usa o partido de hoje, inclusive nos anos passados. A tela agora diz isso.
- `mais_faltoso` saiu da resposta de `/rankings/destaques`.

## Revisitar quando

A curadoria precisar de mandatos com datas próprias (suplente, licença, troca de Casa), ou em 2030, antes da 59ª.
