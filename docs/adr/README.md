# Decisões de arquitetura (ADRs)

Cada arquivo registra uma decisão: o contexto, o que foi decidido, as alternativas descartadas e o
que muda por causa dela. Uma decisão não é apagada quando muda: ganha o status **Substituída** e
aponta para a que veio depois.

| # | Decisão | Status | Data |
|---|---|---|---|
| [001](001-chave-natural-para-deduplicar-gastos.md) | Chave natural para deduplicar gastos da cota | Substituída pela 005 | 2026-03-27 |
| [002](002-valor-do-gasto-pelo-documento-menos-glosa.md) | Valor do gasto = documento − glosa, não `valorLiquido` | Aceita | 2026-11-17 |
| [003](003-mediana-e-percentil-sem-nota-composta.md) | Mediana e percentil dos pares, sem nota composta | Aceita | 2026-11-05 |
| [004](004-celery-beat-dentro-do-worker.md) | Agendador do Celery dentro do worker | Substituída pela 014 | 2026-11-19 |
| [005](005-gastos-identificados-pelo-lancamento-da-camara.md) | Gastos da Câmara identificados pelo lançamento, não pela chave natural | Aceita | 2026-12-06 |
| [006](006-gastos-fora-do-padrao-pelo-percentil-99.md) | Gasto fora do padrão = entre as 1% maiores da categoria, na Casa e no ano | Aceita | 2026-12-06 |
| [007](007-railway-como-codigo-so-para-api-e-site.md) | Railway como código só para a API e o site | Aceita | 2026-12-23 |
| [008](008-etica-de-carga-em-massa-rotulada-nao-oculta.md) | Registro de ética de carga em massa aparece rotulado como "não conferido", não é ocultado | Aceita | 2026-12-26 |
| [009](009-rotina-da-camara-rele-o-ano-anterior-ate-marco.md) | A rotina diária de gastos da Câmara relê o ano anterior de janeiro a março | Aceita | 2026-12-26 |
| [010](010-site-e-api-hibernam-sem-acesso.md) | Site e API hibernam quando ninguém acessa | Aceita | 2026-12-27 |
| [011](011-troca-de-legislatura.md) | Na troca de legislatura, a ficha segue os registros da pessoa, não o cargo de hoje | Aceita | 2026-12-27 |
| [012](012-emendas-coletadas-pelo-pc.md) | Emendas coletadas pelo PC, não pelo servidor | Aceita | 2026-12-29 |
| [013](013-o-que-estava-em-votacao-vem-da-fonte.md) | O que estava em votação vem da fonte, com explicação fixa por tipo | Aceita | 2026-12-29 |
| [014](014-rotina-diaria-por-cron.md) | Rotina diária por Cron do Railway, sem worker ligado | Aceita | 2027-01-02 |

Modelo para uma nova: [000-modelo.md](000-modelo.md).
