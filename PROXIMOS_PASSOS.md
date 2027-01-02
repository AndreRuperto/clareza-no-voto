# Próximos passos

## 02/01/2027: rotina diária por Cron, sem worker ligado (branch `infra/rotina-por-cron`)

O Celery Worker custa cerca de US$ 1,40 por mês para trabalhar 42 minutos por dia. Motivo e consequências: [ADR 014](docs/adr/014-rotina-diaria-por-cron.md).

- [ ] André: mergear.
- [ ] **Depois do merge**, no serviço Celery Worker: comando `python -m app.services.sync_jobs agendados`, cron `0 * * * *`, e publicar. Antes disso o worker segue como está.
- [ ] Conferir no painel a primeira rotina com executor "Cron".
- A importação do TSE depois da posse de 06/01 passa a ser por comando: `python -m app.workers.sync_eleitos_tse 2026` (com `--simular` antes). Depende do PR 127.

## 31/12/2026: testes do back-end param fora do ambiente do projeto (branch `fix/testes-no-ambiente-certo`)

Com o Python do PC, de bibliotecas mais velhas, os testes acusavam falhas que não existem. Aconteceu em três sessões, de 10/11 a 09/12.

- [x] `backend/tests/ambiente.py` compara o que está instalado com `requirements-dev.txt` antes de tudo. Diferente: para e mostra o comando com o `.venv` certo, inclusive a partir de uma worktree.
- [x] O README mandava instalar no Python que estivesse ativo; agora cria o `.venv` antes.
- [x] Prova: com o Python do PC, para em 3 s com código 4. No `.venv`, 468 passaram e 2 pulados; ruff ok.
- Quando uma versão mudar em `requirements*.txt`, o `.venv` antigo também para, com o comando para atualizar.
- [ ] André: mergear. Mexe em `backend/`, então publica Backend e Celery Worker, sem mudar o código deles.

## 31/12/2026: merge de documentação deixa de publicar os serviços (no ar)

Todo merge na `main` publicava Backend, Frontend e Celery Worker, mesmo quando só mudava documentação. Cada um acordava o site e a API da hibernação e reiniciava o Celery. O `.railway/railway.ts` agora declara watch paths: o Backend só publica com mudança em `/backend`, e o Frontend, em `/frontend`.

- [x] `railway config plan` em 31/12: 2 mudanças, só `build.watchPatterns` do Backend e do Frontend, nada a criar nem a apagar.
- [x] `railway config apply` rodou em 31/12, com o sim do André. Backend e Frontend publicaram com sucesso, o plano seguinte veio sem diferença e site e API responderam 200. O Celery Worker não reiniciou.
- [x] Celery Worker, que fica fora do arquivo ([ADR 007](docs/adr/007-railway-como-codigo-so-para-api-e-site.md)): watch path `/backend/**` gravado no serviço em 31/12, com o sim do André, sem reiniciá-lo. Aparece no painel em Settings > Build > Watch Paths.
- [x] Prova em 31/12: o merge do [123](https://github.com/AndreRuperto/clareza-no-voto/pull/123), que só mexeu em `.railway/` e neste arquivo, ficou como "SKIPPED" nos três serviços. Nenhum publicou, o Celery Worker não reiniciou e o site seguiu dormindo.
- Mudança em `.railway/railway.ts` segue pedindo `railway config apply`. Para publicar sem mexer no código, usar "Deploy Latest Commit" no painel: commit vazio não publica mais.

## 31/12/2026: votos que faltavam em votações já gravadas (branch `fix/votos-faltando`)

A votação com pelo menos um voto gravado contava como completa e não era relida, então o voto de quem foi cadastrado depois não entrava. Agora ela só está completa quando os votos sim, não e abstenção alcançam o total escrito na descrição. Sem migration.

- [x] "Completar votos da Câmara" rodou em produção em 31/12, depois do deploy do [121](https://github.com/AndreRuperto/clareza-no-voto/pull/121): 3.384 votos acrescentados, sem erro e sem repetição (de 521.003 para 524.387). As votações incompletas caíram de 137 para 40.
- [x] Votação `2233802-424` (PEC 221/2019, 1º turno) conferida: os seis suplentes têm o voto, 494 de 494.
- As 40 que restaram: 31 estão sem votos na API da Câmara, 1 (`2645346-18`) vem com o tipo do voto vazio e 8 têm total diferente do escrito na descrição (4 delas incluem obstruções).
- Votação sem total na descrição segue como antes.
- Senado: a rotina relê todos os votos da janela, sem esse defeito. Fora da janela de 60 dias, rodar o job "senado" com período maior.

## 29/12/2026: quatro PRs no ar e carga das votações antigas

Mergeados com o sim do André e publicados. API, prontidão e site responderam 200 depois do último deploy.

- [x] [106](https://github.com/AndreRuperto/clareza-no-voto/pull/106): o ranking e a ficha avisam que a fidelidade usa o partido atual.
- [x] [107](https://github.com/AndreRuperto/clareza-no-voto/pull/107): o que estava em votação, com explicação e link oficial. Trouxe migration (`c4e8a1f6d2b9`, só acrescenta).
- [x] [108](https://github.com/AndreRuperto/clareza-no-voto/pull/108): filtros, ordem e página dos rankings e dos vereadores no endereço.
- [x] [109](https://github.com/AndreRuperto/clareza-no-voto/pull/109): mediana sem dado ausente: a tela mostra quantos ficaram de fora.

**Carga em produção, com o sim do André.** Só as votações com voto nominal, que são as que o site mostra, e só em campo vazio. Não usou o job do painel, porque ele também apaga e regrava presenças.
- [x] Câmara: das 1.692 votações, 1.007 ficaram com o texto da abertura. Em 579 a Câmara não publica esse texto.
- [x] Senado: 448 votações receberam o código da matéria; nenhuma das 452 está sem ele.
- [x] 309 votações antigas da Câmara, gravadas sem o identificador oficial, foram ligadas por data e descrição iguais, só quando havia um único candidato.
- [x] As 106 votações da Câmara que tinham ficado sem identificador foram comparadas voto a voto com o arquivo anual de 2025 da Câmara (`votacoesVotos-2025.csv`). 39 foram ligadas (16 com texto; nas outras 23 a Câmara não publica).
- [x] 62 delas eram repetição de uma votação já gravada. Foram apagadas em 29/12, com o sim do André: 16.469 votos contados em dobro em 528 parlamentares. Cada voto foi conferido na votação que ficou. A cópia de antes está fora do repositório.
- [ ] 5 votações de comissão, de julho e setembro de 2025, não batem com nenhuma oficial e seguem sem identificador (`id` 4061, 4091, 4093, 4120 e 4144).
- [x] O teste da carga em março de 2025 usou a rotina normal e criou 239 votações sem voto nominal (`id` 37889 a 38127). Não aparecem nas fichas. O André decidiu deixar.
- [ ] Um deploy reinicia o Celery Worker e derruba o que estiver rodando nele: não mergear durante uma carga.

**Ética: 58 registros da carga em massa revisados e gravados em produção em 29/12, com o sim do André.**
- [x] 37 reescritos, 20 apagados (repetidos ou sem procedimento formal), 3 criados e 3 da rotina com texto novo. O total foi de 177 para 160.
- [x] Estado novo "Desfecho não localizado" (`sem_desfecho`), no ar pelo [112](https://github.com/AndreRuperto/clareza-no-voto/pull/112).
- [x] Regra: fica só o que virou procedimento num órgão oficial contra a própria pessoa. Absolvição e arquivamento ficam, com o resultado escrito. Fonte de imprensa é aceita, com link.
- [x] Registro 45: decisão do STJ localizada e gravada em 29/12. Nenhum registro da carga em massa segue sem conferência.
- [x] Registro 45: o andamento oficial do STJ, de 29/12, mostra recurso pendente contra a decisão de abril de 2026. O registro foi corrigido para "em andamento".
- [ ] Registro 45: acompanhar o julgamento do agravo interno no REsp 2269010 (Segunda Turma; retirado de pauta em 03/12/2026) e atualizar o registro com o resultado.
- [ ] Coleta de processos judiciais: o DataJud recusa a chave do site (401), que é diferente da publicada hoje pelo CNJ. Trocar `DATAJUD_API_KEY` no Railway e testar a coleta.
- Cópia dos registros de antes, propostas e script: fora do repositório, com as cópias do projeto.

## 27/12/2026: pendências da revisão de código de 18/12

Conferidas lendo a branch principal em 27/12, sem rodar testes. As de impacto baixo não entram aqui.

- [x] Emendas podem ir para o homônimo. **Corrigido em 29/12 (branch `fix/emendas-homonimo`):** só liga com o nome inteiro igual, e corrige o dono da emenda já gravada quando a relê. Nas fontes públicas, 245 emendas de 2023 e 2024 (12 autores) também casavam com outro parlamentar; quantas estão erradas no banco de produção não foi medido.
- [x] **Corrigido em produção em 29/12, com o sim do André:** 361 emendas (2023 a 2026) mudaram para a ficha certa, numa transação. Conferido relendo o banco: nenhuma na ficha errada pela regra. Donos antigos, para desfazer: `docs/operations/2026-12-29-emendas-dono-antes-da-correcao.csv`.
- [x] Decidido em 29/12: a coleta de emendas roda toda semana no PC do André, porque o TransfereGov bloqueia o servidor ([ADR 012](docs/adr/012-emendas-coletadas-pelo-pc.md), branch `feat/coleta-emendas-pc`).
- [x] Simulado e gravado em produção em 29/12, com o sim do André: 385 emendas novas (2023 a 2026), nenhuma troca de dono; o banco foi de 39.960 para 40.345. Para desfazer: são as linhas de `emendas_parlamentares` com `id` maior que 39965 e até 40350.
- [x] Tarefa "Clareza no Voto - coletar emendas" no Windows: segunda, 12h10, ou quando o PC ligar. Rodada uma vez por ela em 29/12, resultado 0. Log em `logs/coletar_emendas.log`. Ela roda o script da pasta `C:\projetos\clareza-no-voto`: numa branch sem o script, falha.
- [ ] 04/01/2027: conferir no log a primeira execução pelo horário.
- [ ] Nomes diferentes na fonte e no cadastro deixam emendas de fora: "Fausto Santos Jr." (cadastro: Fausto Jr.; 30 de 2025 e 2026) e "Professora Dorinha Seabra Rezende". Sugestão: uma lista curta de apelidos conferidos à mão em `achar_dono`.
- [x] Tratamento só no cadastro ("Dr. Ismael Alexandrino") também é ignorado na comparação (branch `fix/emendas-fonte-bloqueada`).
- [ ] Emenda antiga cujo autor não está no cadastro (ex.: Vavá Martins, 4 emendas, que casava com Vavá) continua com o dono errado: a rotina avisa no log, mas não apaga. "Professora Dorinha Seabra Rezende" (19) também não liga mais, porque o cadastro usa o nome sem "Rezende".
- [ ] Erro de ranking fica em cache e nunca é refeito (`frontend/src/app/rankings/page.tsx:148`). 'erro' é truthy no cache, então o mesmo filtro nunca é refeito e não há botão de tentar de novo. Esforço pequeno.
- [ ] Falha de rede na renovação apaga a sessão (`frontend/src/lib/api.ts:75`). O catch da renovação apaga os tokens em qualquer erro, inclusive falha de rede ou 502. Esforço pequeno.

## 27/12/2026: troca de legislatura em 01/02/2027 (branch `fix/virada-legislatura`)

Precisa estar no ar **antes de 01/02/2027**. Decisões e motivos no [ADR 011](docs/adr/011-troca-de-legislatura.md). Sem migration.

- [x] Ficha: o "Mandato" só passa para 2027 a 2030 quando a pessoa tiver 10 sessões nele; até lá mostra 2023 a 2026. Quem saiu mantém o mandato que teve.
- [x] Medianas dos anos passados não mudam quando um colega deixa o cargo.
- [x] Gastos (90 dias), votos e emendas de quem saiu continuam entrando.
- [x] Rotina diária começa pelo cadastro e relê as votações do primeiro mês da legislatura, para não perder votos de deputado novo.
- [x] "Mais faltas no plenário" saiu do painel, e falta de deputado não aparece mais como "sem justificativa": a Câmara não informa o motivo.
- [x] Falha de rede não vira mais "Não achamos este parlamentar" nem aba vazia: a tela avisa e oferece "Tentar novamente".
- [x] Troca simulada com as datas de 31/01, 01/02 e 15/03/2027 (`backend/tests/test_virada_legislatura.py`). Suítes verdes no SQLite, no Postgres com Redis e no Vitest; lint, tipos e build também.

Não conferido: as telas num navegador, o smoke do Playwright (roda no CI do PR) e a API da Câmara de verdade, que o ambiente desta sessão não alcança.

**Só dá para conferir na data:**
- [ ] 01/02: a Câmara publica o rol da 58ª com os 513 em exercício? Enquanto faltar alguém, o cadastro é recusado inteiro e o site segue com o rol antigo (erro "Rol de deputados em exercício incompleto" na rotina).
- [ ] 01/02: a lista do Senado traz os 54 novos ou reeleitos e marca os que saíram como ex-senador? Ali não há trava pelo número de 81.
- [ ] Primeira semana de sessões: votos e presenças de um deputado novo gravados; ficha de um reeleito ainda no mandato 2023 a 2026.
- [ ] Depois da décima sessão: a ficha do reeleito passa para 2027 a 2030, com as duas legislaturas nos botões.
- [ ] Março: gastos de janeiro de alguém que não foi reeleito aparecem na ficha.

**Decisões pendentes do André:**
- [ ] Ranking de presença não tem mínimo de sessões: em fevereiro, um novato com 1 de 1 fica no topo com 100%. Sugestão: exigir 10 sessões, como na ficha. `test_ranking_presenca_ordena_por_percentual` fixa o comportamento atual.
- [ ] Rankings somam tudo desde 2023. Sugestão: escolher a legislatura.
- [ ] Governadores e deputados estaduais eleitos em 2022 seguem "no cargo" na base depois da posse de janeiro de 2027. `sync_eleitos_tse.py` só conhece 2022 e 2024: falta carregar os eleitos de 2026.
- [ ] Trava no cadastro do Senado (81 cadeiras), como a de 513 na Câmara.

`frontend/src/components/tab-emendas.tsx` não é usado em lugar nenhum (as emendas aparecem em `tab-impacto.tsx`); não mexi. A tabela `teto_cota` segue vazia, então "Uso da cota" continua indisponível, como antes.

## 27/12/2026: Next 16.1.6 → 16.5.3 (branch `fix/atualiza-next`)

Fecha as falhas conhecidas do Next e do `sharp`. As abas de notícias e emendas deixaram de zerar o estado dentro do
efeito (regra nova do lint): a seção remonta ao trocar de político.

- [ ] Depois do deploy: abrir a ficha de um político, as notícias e a prévia do link.
- [ ] `npm audit --omit=dev` ainda acusa 24 pacotes, quase todos trazidos pelo `shadcn` (ferramenta de linha de comando
  listada em `dependencies`). Ver se ele pode ir para `devDependencies`: o CSS dele é usado no build.

## 27/12/2026: hibernação do site e da API (branch `chore/hibernacao-e-robo-da-meta`)

- [x] Hibernação ligada em produção no Frontend e no Backend, direto no Railway; `.railway/railway.ts` passa a registrá-la ([ADR 010](docs/adr/010-site-e-api-hibernam-sem-acesso.md)).
- [x] `robots.txt` no site e na API, só contra o `meta-webindexer`.
- [ ] Depois do merge: abrir `/robots.txt` nos dois endereços e, em alguns dias, conferir se o robô parou e quanto caiu o gasto.

## 26/12/2026: três achados da banca do portfólio (branch `fix/banca-2026-12-26`)

Relatório: `C:\projetos\_auditoria-profissional\banca\2026-12-26-portfolio-full-stack-python.md`; achados em `banca\rodadas\2026-12-26-portfolio-full-stack-python\tech-lead-backend.json` (R01, R02) e `frontend-senior.json` (E19). **O item 2 precisa estar no ar antes de 01/01/2027: depende do merge do PR.**

- [x] **Ética de carga em massa rotulada** ([ADR 008](docs/adr/008-etica-de-carga-em-massa-rotulada-nao-oculta.md)): a API devolve `conferido` em cada registro, a aba mostra o selo "Não conferido" e o topo da ficha diz quantos não foram conferidos. Sem migration.
- [x] **Rotina da Câmara relê o ano anterior de janeiro a março** ([ADR 009](docs/adr/009-rotina-da-camara-rele-o-ano-anterior-ate-marco.md)): `_anos_a_reler` em `backend/app/workers/sync_gastos.py`, na tarefa do Celery e no job em lotes.
- [x] **Foto que falha vira iniciais**: componente `frontend/src/components/foto-politico.tsx`, usado na busca, em vereadores e no ranking, com um teste que barra `<img>` solto nesses três arquivos.
- [x] README com a contagem de testes de 26/12 (388 no back-end, 69 no front, 8 no smoke).
- [x] PR #95 mergeado em 26/12 (com o pedido do André) e publicado. Conferido em produção: 20 registros de `curadoria_em_massa` saem com `conferido: false`; o selo aparece no topo da ficha e na aba, em tela de celular; foto que falha vira iniciais.
- [x] 2025 corrigido em produção em 26/12 (`_corrigir_sinal_gastos_camara(2025)` para os 1.253 com cadastro na Câmara, sem erro): de 257.765 para 257.846 linhas; o político de id 1 foi de 448 para 449. Cópia de antes e log em `C:\projetos\copias\clareza-no-voto\` (`2026-12-26-gastos-2025.csv.gz` e `2026-12-26-correcao-2025.log`).
- [x] Estado "Não conferido" no board "Estados do domínio" da prancha.
- [ ] Em janeiro: conferir no log da primeira rodada que a rotina pediu 2026 e 2027.
- [x] (26/12) Estudo de caso no portfólio cita os registros de ética de imprensa (PR #77 do Portfolio-AndreRuperto, aguardando merge).
- [x] (26/12) Testes locais verdes (386 passaram, 2 pulados) num ambiente só do projeto: `py -3.12 -m venv .venv`, `.venv\Scripts\python -m pip install -r backend/requirements-dev.txt` e, em `backend`, `..\.venv\Scripts\python -m pytest -q tests` com `DATABASE_URL=sqlite+aiosqlite://`. O `python` global segue com bibliotecas antigas, de propósito.

Pendentes da banca, fora deste trabalho: gastos do Senado, backup e restauração, `Literal` no admin.

## 23/12/2026: configuração do Railway em `.railway/railway.ts` (branch `chore/railway-iac`)

O Railway deixa de ler `railway.toml` em 01/01/2027. O arquivo novo cobre só o Backend e o Frontend ([ADR 007](docs/adr/007-railway-como-codigo-so-para-api-e-site.md)). O plano de 23/12 mostra 4 alterações, nenhuma remoção. Aplicado em produção em 23/12, às 18h41 (Brasília).

Ordem (PowerShell, na raiz do repositório; `npm install` em `.railway` na primeira vez):
- [x] `railway config plan`: conferir que só aparecem o Backend e o Frontend.
- [x] `railway config apply`, **antes** do merge: os dois deploys terminaram com sucesso, `/health` e o site responderam 200, e o plano ficou sem diferenças.
- [x] Merge do PR #93 (23/12, 18h57): os três deploys terminaram com sucesso, já sem os `railway.toml`; `/health`, `/ready` e a página inicial responderam 200.
- [x] Serviço "Verificacao temporaria" apagado do Railway em 23/12, com o sim do André. Estava parado, e as senhas que guardava também estão no Backend ou no Postgres.

## 20/12/2026: rotina do Conselho de Ética (#89, no ar)

- Causa dos registros ausentes: sem o parâmetro `ano`, a API da Câmara só devolve o que tramitou nos últimos 30 dias (2 de 111 representações). Causa dos registros parados: a rotina pulava o que já existia. Causa da duplicata 103: quando os detalhes falhavam, ela gravava outro endereço para a mesma REP.
- Agora a rotina pede todos os anos desde 2020, atualiza a situação, identifica a REP pela ficha da Câmara e não toca em registro de curadoria ou corrigido à mão. Status novos: `encerrado_conselho`, `prejudicado` e `retirado`. "Encerrado no Conselho" não diz o resultado: pode ser arquivamento ou punição com recurso.
- Simulação com a cópia dos dados de produção: 75 registros novos (59 arquivados), em 42 deputados; 14 mudam de situação; a segunda rodada não muda nada.
- [x] Cópia em JSON de `apontamentos_eticos` feita antes do merge (103 registros, fora do repositório).
- [x] Registro 47 (Glauber Braga) corrigido em produção: "Concluído", suspensão de seis meses pelo Plenário, fonte da Câmara.
- [ ] Conferir se a primeira rodada em produção gravou os registros novos.
- [x] Duplicata 103 apagada em produção (20/12/2026, com o sim do André). Era igual à 101 (REP 4/2026, Rogério Correia), só com o endereço da ficha. A 101 tem o endereço do inteiro teor, que a rotina também reconhece: na próxima rodada ela troca o endereço para o da ficha e não cria outra. A 103 está na cópia de 20/12, fora do repositório.
- [ ] Revisar a curadoria que a fonte contradiz ou que repete as representações: as em andamento 26, 27, 28, 34, 35 e 39.
- [ ] Seis REPs seguem sem ligação automática (nome civil, "em face de" ou vários deputados na ementa): 2/2021, 10/2022, 15/2023, 28/2023, 29/2023 e 3/2026. A 8/2023 (seis deputadas) também.
- [x] Os dez registros com tipo "condenação criminal" foram conferidos nas fontes e oito foram corrigidos em produção (20/12/2026, `verificado_por` = `curadoria_manual`). Cópia de antes fora do repositório, em `C:\projetos\copias\clareza-no-voto\`:
  - 15 a 18: ações cíveis (danos morais), não criminais. Tipo "condenação cível", com vara, valor e data de cada decisão.
  - 65: o texto afirmava como fato uma acusação da qual o deputado foi absolvido pelo TJDFT em 09/2019. Tipo "processo criminal", texto com a condenação de 1ª instância e a absolvição, fonte da Agência Brasil.
  - 80: condenações do Tribunal de Contas de MS, suspensas por liminares. Tipo novo "condenação no Tribunal de Contas" (aparece com o ícone genérico), status "Em andamento". Valores e "improbidade" sem fonte saíram.
  - 48: perda do mandato por faltas (04/2025), depois de o Conselho aprovar a cassação; a condenação criminal já está no 87. Tipo "quebra de decoro", status "Concluído".
  - 87: condenação no STF confere; saíram "tornozeleira" e "grilagem de terras", que a fonte não traz; entrou "Cabe recurso".
  - 66 e 12 conferem e ficaram como estavam.
- [ ] Registro 66: a data gravada é 2019, mas a notícia cita 2020. Confirmar a data do julgamento no TRF-3 antes de mudar.
- [ ] Depois da rodada da rotina de 21/12 (por volta das 8h): conferir se o registro 13 virou "Encerrado no Conselho" (#90).
- [ ] Ainda não conferidos nas fontes: os demais registros de curadoria em massa ("condenado", "absolvido", "investigação"). A mesma revisão vale para eles.

**Decisão: registro 13 (REP 5/2024), que seguia "Em andamento" depois da votação no Plenário.**
- Opinião 1: marcar como "Concluído" à mão. Opinião 2 (independente): "Encerrado no Conselho", mantendo os dois registros.
- Ficou a segunda, pela rotina e não à mão: a ficha da Câmara traz a situação em branco em 3 das 111 REPs (29/2023, 5/2024 e 25/2025), e o andamento mais recente do histórico traz a situação nas três. A rotina passa a ler o histórico nesse caso.
- O resumo da aba e o topo da ficha passam a contar os "Concluído": sem isso, um deputado suspenso ficaria sem aviso no topo. No ar desde #90.

## 20/12/2026: auditoria de custo no Railway (produção, somente leitura)

- Postgres: 16 índices de `id` duplicam a chave primária (67.665.920 bytes); a tabela `gastos` tem cerca de 180 mil linhas mortas (19,04% das vivas). Não remover índices diretamente da produção. PR separado prepara a migração reversível `7da20c6d12a1`: retira apenas os 16 índices simples redundantes e adequa os modelos. As 16 chaves primárias permanecem; nenhuma linha é apagada. A segunda medição de 20/12 registrou 67.674.112 bytes (67,7 MB) nesses índices.
- O recalculador de atípicos regravava todos os marcados duas vezes em cada rodada, mesmo quando nada mudou. Esta branch mantém a regra da ADR 006 e atualiza apenas as diferenças, em lotes de 5.000. O teste de regressão verifica ausência de UPDATE na segunda rodada idêntica. Sintaxe Python e cinco cenários simulados da lógica conferidos localmente; suíte real depende do CI.
- O Postgres registrou 2.828 arquivos temporários (14,6 GiB acumulados, sem data de reset disponível). Não é possível atribuir esse volume a uma consulta nem estimar economia com precisão; `pg_stat_statements` não estava instalado.
- Não alterar Celery, parâmetros globais do Postgres, nem compactar com VACUUM FULL sem avaliação específica; o worker mantém tarefas agendadas e manuais.
- PR #87 mergeado, deploy do backend em `0eae748` confirmado como SUCCESS. A migração nova usa `DROP INDEX CONCURRENTLY IF EXISTS`, evitando bloquear escritas como uma remoção convencional; ainda pode esperar transações antigas. A reversão recria os índices e deve ser feita em janela de manutenção. Não executar diretamente na produção; aguardar CI (upgrade, alembic check, downgrade/upgrade e testes) e aprovação de merge. Depois conferir ausência dos 16 índices e presença das PKs no Railway. A redução de armazenamento lógico não implica redução imediata do volume cobrado.
- Após CI e merge: comparar WAL, CPU e memória em janelas equivalentes e confirmar a contagem de marcados, sem disparar reprocesso só para medir. Nenhuma economia monetária foi comprovada ainda.

Histórico abaixo: 09/12/2026 · branch `main` (tudo daquela sessão já mergeado e no ar)

## Onde paramos (09/12/2026)

A sessão de 09/12/2026 partiu do relatório "Clareza no Voto: pesquisa de melhorias". Os PRs #79, #80, #81 e #82
foram mergeados, e o Railway publicou o backend e o front. Conferi no ar o site, a API e a migração.

| PR | O que entrou |
|---|---|
| #79 | Falha de consulta não vira "nenhum registro": ética e processos, votações e impacto mostram "Tentar novamente" (`falha-consulta.tsx`, `lib/consulta.ts`). |
| #80 | O valor das emendas passa a se chamar "valor dos planos" de emendas Pix, com a nota "O pagamento não é apurado" e o rateio estimado. A busca e a página inicial não rolam de lado a 320 px. |
| #81 | O marca-texto do tema escuro vira âmbar `#846612`; o texto claro sobre o amarelo dava 1,2:1. Logo nova, colchetes de revisão (`docs/marca/MARCA.md`): favicon, ícone da Apple, og-image, cabeçalho, rodapé e todos os boards da prancha. |
| #82 | Processo só aparece com o CPF do parlamentar numa parte (`classificar_vinculo`, migração `a7c1e9d3f5b2`). Os 6.658 antigos ficaram `sem_partes`, ocultos e não apagados. Ficha, indicador e ranking de processos estão vazios, com explicação. O selo mostra o papel da fonte, nunca "Réu". |

**Decisões**
- **Processos:** ocultar e explicar. A busca antiga ligava por trecho de nome, e a base pública do DataJud não traz as partes.
- **Acervo:** fica oculto até existir uma fonte com as partes; só então apagar, com cópia antes.
- **Logo:** colchetes. Foi a escolha do frontend sênior da banca, numa consulta, depois de 12 sementes e 3 conceitos testados.

**Pendências.** Estão no Tico com a etiqueta "clareza"; o número entre parênteses é o id. Marcar como feita no Tico ao concluir.
- [ ] (64) Processos: achar uma fonte com as partes do processo e preencher `politicos.cpf`, que está vazio nos 594 deputados e senadores.
- [ ] (65) Apagar os 6.658 processos `sem_partes`, com cópia em JSON antes. Só depois do item 64.
- [x] (66) Objeto votado e link da deliberação oficial nas votações: [107](https://github.com/AndreRuperto/clareza-no-voto/pull/107), no ar em 29/12.
- [x] (67) Filtros do ranking no endereço da página: [108](https://github.com/AndreRuperto/clareza-no-voto/pull/108), no ar em 29/12.
- [x] (68) Mediana separando ausente de zero: [109](https://github.com/AndreRuperto/clareza-no-voto/pull/109), no ar em 29/12.
- [ ] (69) PR 6: pilotos de execução financeira e de cobertura municipal.
- [ ] Logo: busca de anterioridade no WIPO e no INPI (ver `docs/marca/MARCA.md`).
- [x] (62) Contagem do Playwright no README (8 testes) — feito neste commit.

**Para retomar**
- **Contar em produção (só leitura):** `railway ssh --service Backend -- "python -c ..."`. O nome do serviço é `Backend`, não `clareza-no-voto-api`.
- **Testes locais:** `cd backend && python -m pytest -q`. Duas falhas são só do ambiente local (falta o `pytest-httpx`; `redis-py` antigo); no CI passam.
- **Front:** `cd frontend && npx vitest run && npx playwright test`.
- **Merge:** a `main` exige a branch em dia com ela (`gh pr update-branch N`, esperar o CI, depois `gh pr merge N --merge`).

## 09/12/2026: pesquisa de melhorias, PR 1 (erro não é ausência)

Relatório "Clareza no Voto: pesquisa de melhorias" (09/12/2026) propôs seis PRs. Este é o primeiro.
- Ética e processos, votações e "Emendas e atuação" agora separam três casos: a fonte respondeu com dados,
  respondeu vazia, ou falhou. Falha total mostra "Não foi possível consultar agora" com "Tentar novamente";
  falha parcial mantém o que veio e avisa qual fonte ficou pendente. Ausência só é afirmada para a fonte que
  respondeu. Componentes: `falha-consulta.tsx` e `lib/consulta.ts`.
- Votações: erro na página 2 não mostra os votos da página 1 sob "2 de N"; trocar de parlamentar não mostra os
  votos do anterior enquanto carrega (e volta para a página 1).
- Testes: as nove combinações ética × processos, troca de parlamentar, erro de paginação e as falhas do impacto.
- [x] PR 3 + 4 (baixo esforço, #80): mesmo nome para o valor das emendas no README, ficha e ranking ("Valor dos planos
  de transferências especiais", "O pagamento não é apurado neste indicador", rateio estimado entre áreas) e
  `min-w-0` no contêiner do campo da busca (320 e 360 px sem rolagem horizontal).
- [x] PR 2 (alto, #82): vínculo judicial só com identidade confirmada (coletor aceita trecho de nome e resultado sem
  polo); "Réu" vira o papel que a fonte descreve; revisar o acervo.
- [ ] Objeto votado, filtros na URL e mediana: PRs abertos em 29/12 (ver o topo).
- [ ] PR 6: pilotos de execução financeira e cobertura municipal.

## 08/12/2026: banca 2.1.1 do portfólio (r134 a r138)

- r134: `POST /sync/gastos` enfileira o job `gastos` do painel (202, e 409 se já houver um na fila ou rodando).
  Saíram os parâmetros `offset`/`limit`: o job do painel cobre deputados e senadores do ano.
- r135: todo o router de políticos recusa parâmetro desconhecido (422); `cargo` e `estado` aceitam só os valores
  gravados e as 27 UFs; as datas das rotas de sync são validadas como `date`.
- r136: `requirements-dev.txt` com pytest, aiosqlite e pip-audit; a imagem instala só o runtime. `python-jose`
  e `passlib` saíram (PyJWT e bcrypt direto; os tokens já emitidos continuam valendo, é o mesmo HS256).
  FastAPI 0.115 → 0.165.2 (Starlette 1.10) e python-multipart 0.0.34, porque o pip-audit apontava falhas
  conhecidas nas versões antigas. O CI roda `pip-audit` no runtime.
- r137: a tarefa Celery de gastos só repete erro passageiro (`ConsultasFalharam`, rede); `QuedaSuspeita` e erro de
  dados vão direto para revisão. A paginação de despesas para com erro em 200 páginas.
- r138: `tests/test_banca_0812.py` percorre todas as rotas `/admin` e `/sync`: exige `get_admin_user`, 401 sem
  token e 403 para usuário comum.
- [ ] Depois do deploy: conferir `/ready`, um login e uma sync do painel em produção (mudou a versão do FastAPI).
- [ ] Conferir no Railway, sem ler o valor, se a `SECRET_KEY` tem 32 bytes ou mais (o PyJWT avisa quando é menor).

## 08/12/2026: recomendações P3 da banca (r109, r110, r118)

- Lint de verdade: ruff no back-end (regras em `backend/pyproject.toml`) e ESLint no front-end, os dois limpos, num
  job `lint` novo do CI. Falta pôr o job `lint` entre os obrigatórios do ruleset da `main` (configuração do GitHub).
- README com a contagem real dos testes (277 no back-end, 21 Vitest, 4 Playwright) e como contar.
- Limite de tentativas de login no Redis da fila do Celery, com reserva na memória se o Redis cair. Conferir no
  Railway, sem mudar nada, se o serviço da API tem `REDIS_URL` (sem ela o limite continua só na memória).

## 06/12/2026: execução #52 e duplicatas de 2026

#57 e #58 mergeados. Execução #52 (`gastos_sinal`): **sucesso, 104 de 104 passos, 0 erros**. Sem `id_lancamento`
sobraram 0 linhas em 2023 e 2024, 1 em 2025 e 2.751 em 2026.

- **2.592 dessas linhas são duplicatas** (R$ 2.725.898,51, 415 deputados, datas de 01/01 a 08/03/2026): a linha
  antiga tinha CNPJ vazio, a Câmara passou a mandar o CNPJ e o reprocesso inseriu o lançamento novo ao lado.
  Correção nesta branch: adoção também pela chave com CNPJ vazio, e `scripts/limpar_gastos_duplicados.py`
  (sem `--aplicar` só mostra).
- **160 linhas sem par exato** (R$ 932 mil; 118 com CNPJ, 42 sem): ainda não analisadas.

- [x] #59 mergeado; as 2.592 duplicatas já foram apagadas em produção.
- [x] **As 160 linhas sem par (R$ 932.659,43, 82 deputados, 16/12/2025 a 29/10/2026) não existem mais na Câmara**
      (conferidas uma a uma na API: 56 com valor corrigido em centavos, cujo lançamento corrigido já está gravado;
      97 sem nada igual; 7 com o mesmo valor noutro dia e outro `codDocumento`). Caso visível: Julia Zanatta 2026
      tem R$ 10.693,50 a mais que a Câmara. Branch `fix/legadas-orfas`: reprocesso sem erro retira as linhas
      antigas que sobraram; `limpar_gastos_duplicados.py --orfas --copia <arquivo> --aplicar` para a limpeza de agora.
- [x] #60 mergeado e as 160 apagadas em produção (cópia em `Documentosackups-clareza6-12-06-gastos-orfas-160.json`,
      fora do repositório). Linhas da Câmara sem `id_lancamento` desde 2023: 0. Julia Zanatta 2026 e Carlos Gomes 2024
      iguais à Câmara.
- [x] `scripts/medir_producao.py` (`docs/measurements/2026-12-06-2206-depois-do-reprocesso.json`): nenhum total anual
      negativo na amostra; 2024 e 2026 completos para os 40; ficha de gastos p50 302 ms.
- [x] **`flag_atipico` nunca foi calculado** (falso em todos os gastos de produção). Regra nova na ADR 006: entre as 1%
      maiores da mesma categoria, Casa e ano (grupos com 100+ despesas, só positivos); recalculada no fim da carga de
      gastos e do reprocesso. Em produção, só leitura: 8.728 marcadas, R$ 86,5 mi, 631 parlamentares, consulta de 3,3 s.
- [x] Marcação rodada em produção depois do deploy do #63 (06/12, 22:48): 8.728 marcadas em 13,6 s. Ficha do Julio
      Lopes (id 275): 95 despesas fora do padrão, R$ 953.495,43; mediana dos 513 deputados: 8.
- [x] Datas erradas vêm do **Senado** (não da Câmara): ~25 despesas de 2023 a 2026 com o ano digitado errado na fonte
      (0202, 1965, 2002, dezembro de 2026…). Branch `fix/datas-senado`: a carga guarda o ano informado pelo Senado em
      `ano_competencia` (e completa as linhas antigas), totais e marcação usam esse ano, a ficha avisa "Data errada na fonte".
- [x] #65 mergeado e aplicado (06/12): carga do Senado de 2023 a 2026 completou o ano de 72.129 linhas antigas
      (sobraram 282 sem correspondência na fonte, que ficam pelo ano da data) e trouxe 48 despesas que faltavam;
      33 despesas com data errada na fonte (32 do Senado, 1 da Câmara); marcação refeita: 8.722. Conferido na ficha do
      Marcos Rogério (id 516): "24/02/0202 · Data errada na fonte · conta em 2025".
- [x] A rotina diária relê todos os anos do mandato no Senado (de 2023 até o ano corrente), não só o corrente:
      despesas lançadas com atraso em anos fechados passam a entrar sozinhas (branch `fix/senado-anos-e-indicadores`).
- [x] Indicadores (uso da cota, fora do padrão) contam a despesa com data errada pelo ano informado (`gasto_no_periodo`).

## 06/12/2026: reprocesso dos gastos em produção (execução #51) e correção

#55 e #56 mergeados e no ar. O reprocesso (`gastos_sinal`, disparado pelo painel às 14h22 UTC) terminou como
"parcial": 63 lotes ok, 41 com erro.

- **2023 e 2024 reprocessados.** Carlos Gomes (id 75) em 2024: R$ 6,40, 19 lançamentos (era −R$ 2.826,31).
- **2025 e 2026 não gravaram nada:** desde 2025 a Câmara manda `codDocumento` como UUID (36 caracteres) e a coluna
  tinha 30. O erro não era `IntegrityError` e derrubava o lote de 50 inteiro. Correção nesta branch: coluna com 64
  (migração `a1b2c3d4e5f7`) e qualquer recusa do banco fica no parlamentar (`GravacaoFalhou`).
- **16 totais anuais negativos (2023 e 2024) vêm da própria Câmara** (conferidos 4 na API: batem centavo por centavo;
  são compensações de passagem lançadas num ano sem outras despesas, quase todos ex-deputados). A checagem agora
  compara o total gravado com o da Câmara e só acusa negativo que a fonte não tem.

- [ ] Merge deste PR e deploy.
- [ ] Rodar de novo "Corrigir sinal dos gastos da Câmara" (cobre 2023 a 2026; 2023 e 2024 só atualizam o que mudou).
- [ ] Conferir: nenhuma linha da Câmara sem `id_lancamento` desde 2023; `scripts/medir_producao.py`.
- [ ] Recalcular `flag_atipico` depois.

## 06/12/2026: rodada 3 da banca ("Arruma tudo"), branch `fix/banca-rodada-3`

Base: `fix/migracoes-banco-novo` (#55). Quando o #55 entrar, este PR passa a mostrar só o que é dele.

| O quê | Como |
|---|---|
| Testes de dados | Total anual negativo e contagem gravada x resposta da Câmara falham o job (`DadosInconsistentes`, "REVISAR"); rotina diária termina com "Conferir se os dados de hoje chegaram" (gasto > 45 dias, votação e presença > 60) |
| Ficha | 404 e 422 (parâmetro desconhecido) em todas as 12 rotas `/politicos/{id}/...` por dependência; 401 sem token; resumo de gastos com `SUM`/`COUNT`/`GROUP BY` e `percentile_cont` no Postgres; `?ano=` nos gastos |
| Comparação lenta | `_alinhamento` conta no SQL e guarda por período (chave muda com voto ou orientação nova). Medido em Postgres local, 513 mil votos: 3,0 s → 1,5 s na 1ª visita, ~0 depois (`docs/measurements/`) |
| CI | Suíte inteira também num Postgres 16 (passou aqui: 232 + 1 pulado); teste instável de `test_sync_jobs` agora espera a tarefa (6 rodadas seguidas verdes) |
| Celular e textos | Despesas em cartões a 375 px; chips "Ou escolha seu estado" na home; busca por estado mostra "N senadores, M deputados federais e K vereadores"; "Uso da cota" diz que falta o limite de <UF>; sem "mais que 0% dos colegas" |
| Proteção da `main` | Tentada: o GitHub recusa (403) em repositório privado no plano grátis |

- [ ] Merge do #55 e deste PR (o André faz).
- [ ] Depois do deploy, avisando o André antes: job "Corrigir sinal dos gastos da Câmara" para 2023 a 2026; depois
      `scripts/medir_producao.py`, Carlos Gomes (id 75, 2024 deve dar R$ 6,40) e o tempo da comparação na ficha.
- [ ] Se o reprocesso acusar "REVISAR", abrir os casos no painel antes de rodar de novo.
- [ ] Recalcular `flag_atipico` depois do reprocesso.
- [ ] Repositório público (decisão do André); aí ligar a proteção da `main` com `backend`, `migracoes` e `frontend`.

## 06/12/2026: achados da banca (auditoria `banca/2026-12-06-clareza-no-voto.md`)

| Commit | O quê |
|---|---|
| auth | Access token com `type: access`; refresh não vale mais como access (teste). API não sobe fora de dev com `SECRET_KEY` padrão ou curta (`AMBIENTE`, detectado no Railway por `RAILWAY_ENVIRONMENT_NAME`) |
| ficha | `/politicos/{id}/gastos`, `/votacoes`, `/presenca` paginados (`itens`, `total`, `page`, `per_page`, `resumo`) e 404 para id inexistente; frontend e MCP adaptados |
| gastos | Chave `id_lancamento` (hash do que a Câmara publica + ocorrência), colunas `cod_documento`, `cod_lote`, `parcela`, `num_documento`, `ano_competencia`; `valor` em `Numeric(12,2)`; reprocesso atualiza no lugar; ADR 005 (001 Substituída). Causa do Carlos Gomes confirmada: 3 passagens iguais em 03/12/2024 viravam uma |
| votos | `UniqueConstraint(politico_id, votacao_id)`; `IntegrityError` nos gastos faz o job falhar (`GravacaoFalhou`) |
| busca | "Bahia" vira o filtro do estado, com aviso e botão para buscar no nome; senadores e deputados antes de vereadores |
| ficha de gastos | Total, despesas, mediana e média no topo; indicador não diz mais "0 despesas, somando R$ 0" |
| docs | README (CI verde, 212 testes, sinal, Como rodar), `.env.example` pronto para o compose, `npm run db:seed`, CI com Postgres 16 para as migrações |

Conferido: 212 testes locais, `next build`, telas de busca e ficha no navegador (desktop e 375 px) com API local e seed.
Não conferido: migrações num Postgres de verdade (Docker parado aqui; o job novo do CI faz isso), produção.

### PR #55 (06/12): migrações do zero e trava contra resposta vazia
- As migrações nunca subiam num banco vazio (`redes_sociais` e `votacoes.id_externo` nasceram fora delas); a
  `dded23da7ef1` cria as duas só quando faltam. CI ganhou `alembic check`.
- O reprocesso não apaga mais lançamentos quando a Câmara devolve resposta vazia, ou deixa de trazer mais de 20%
  do ano (com pelo menos 5 linhas): nada é apagado e o job termina com `QuedaSuspeita` ("REVISAR ...") no painel.
- A `main` ficou vermelha no merge do #54 (job de migrações); volta ao verde com o #55.

### Antes e depois do merge
- [x] `SECRET_KEY` de produção passou na trava (a API do #54 subiu).
- [ ] Proteger a `main` exigindo os jobs `backend`, `migracoes` e `frontend` antes do merge.
- [ ] Depois do deploy: rodar o job "Corrigir sinal dos gastos da Câmara" para 2023 a 2026, para as linhas antigas
      ganharem `id_lancamento` e os lançamentos juntados voltarem. Depois, `scripts/medir_producao.py` e conferir o
      Carlos Gomes (id 75, 2024 deve dar R$ 6,40).
- [ ] Recalcular `flag_atipico` depois do reprocesso.
- [x] Teste instável `test_sync_jobs.py` (rodada 3).
- [x] Atalho "meu estado" na home e testes de dados que falham a rotina (rodada 3).

## O que foi feito nesta sessão

Repaginação visual a partir da prancha **Identidade e sistema de design**
(https://claude.ai/artifact/B2duvhFFMxf54K8eRzyHhS), direção "Tinta, papel e marca-texto".

| PR | O quê |
|---|---|
| #27 | Tokens de cor (claro e escuro), fontes Archivo / Public Sans / IBM Plex Mono, foco, sem animação de entrada |
| #28 | Etiqueta de estado `<Estado>` (cor + ícone + palavra) na ficha e no admin |
| #29 | Marca em SVG, favicon, ícone do iPhone, cabeçalho e rodapé |
| #31 | Rankings públicos em `/rankings` (`/dashboard` redireciona), tabela com mediana |
| #32 | Correção dos gastos da Câmara com sinal trocado (backend) + job de correção |
| #33 | Ficha: lista "Detalhes" no lugar das abas; cores sem julgamento |
| #34 | Home: busca, atalhos de ranking e "Nos dados" |
| #35 | Painel `/admin/sincronizacao` e medição de contraste nos dois temas |
| #36 | Imagem de compartilhamento, busca, login/cadastro, vírgula dos números em mono |
| #37 | Mapa, gráficos de "Emendas e atuação" e ícone da marca no tema escuro; sai o mapa Leaflet sem uso |
| #38 | `/vereadores` no padrão da prancha (passos 1 e 2, lista, ordenação) e legenda do mapa sem transbordar no celular |
| #39 | Job de correção de sinal não quebra mais com nota do ano anterior (UniqueViolation) |
| #40 | `/feed`, `/admin` e `/admin/dados` no padrão da prancha; `/feed` não manda mais para o login antes de ler a sessão |
| este | Páginas "não encontrada", de erro e de ficha inexistente no padrão da prancha; saem os nomes antigos de cor (`civic-*`) |

## Estado atual

- A prancha tem as 7 telas do celular: Início, Rankings, Ficha, Sincronização, Acompanhando, Administração e Página não encontrada.

- Conferido no navegador, nos dois temas: home, rankings, ficha (todas as seções), busca, vereadores, login, cadastro e página 404.
- Todas as telas usam só os nomes da prancha; os nomes antigos `civic-*` saíram do código. A faixa do rodapé virou `faixa`, `faixa-tinta` e `faixa-suave`.
- Páginas logadas conferidas com API e banco locais e conta de teste (ver "Ambiente local de teste"):
  `/feed`, `/admin`, `/admin/dados`, `/admin/sincronizacao`, nos dois temas e a 375 px, sem falha de contraste.
- Contraste medido texto a texto nos dois temas (script em `C:\tmp\clareza-design\contraste.js`):
  nenhuma falha nas telas medidas.
- O lint passa limpo desde 08/12 (os erros de `react-hooks/set-state-in-effect` foram corrigidos).

## Próximos passos

- [x] **01/12: gastos de 2024 e 2025 completos.** A correção só tinha rodado em 17/11, antes do #39 (35 de 104 lotes
      falharam), e nunca de novo. Rodada em 01/12 (execução #45): 104 de 104 passos, 265.677 registros, sem erro.
      Amostra fixa de 40: 2024 de 25 para 39, 2025 de 4 para 38; gastos no banco de 602.067 para 867.454
      (`scripts/medir_producao.py`, `docs/measurements/`). Testes que já falham na `main`:
      `test_worker_runtime::test_celery_redis_transport_accepts_installed_client` e
      `test_data_quality::test_elected_import_scope_preview_limit_and_rerun`.
- [x] Carlos Gomes (id 75): causa confirmada em 06/12 (lançamentos iguais juntados pela chave da ADR 001); corrigido
      pela ADR 005, falta o reprocesso em produção.
- [x] **Rodar uma vez o job "Corrigir sinal dos gastos da Câmara"** (01/12, execução #45) em
      https://clareza-no-voto.up.railway.app/admin/sincronizacao (cerca de 1 h). Até lá, os gastos de
      2023 a 2025 dos deputados continuam negativos no site.
- [x] Rodar de novo o job depois do deploy do #39 (01/12, execução #45, sem erro).
- [ ] Conferir a página de erro (`error.tsx`) quando um erro de verdade acontecer: ela não foi vista no navegador, só a 404 e a de ficha inexistente, que usam o mesmo componente.
- [ ] Recalcular `flag_atipico` dos gastos depois da correção de sinal, se o cálculo usa o valor.
- [ ] Remover `leaflet`, `react-leaflet` e `@types/leaflet` do `package.json` (o mapa Leaflet saiu no #37).
- [ ] Imagem de compartilhamento com a fonte Archivo (hoje usa a fonte padrão do gerador).
- [x] Corrigir os erros antigos de lint (`set-state-in-effect`) (08/12, `fix/p3-banca`).
- [ ] Pôr o job `lint` entre os obrigatórios do ruleset da `main`.
- [x] CI do GitHub voltou a rodar (verde desde 01/12).

## Decisões tomadas

- O agendador do Celery (beat) roda dentro do worker (`-B`), sem serviço próprio no Railway (19/11/2026,
  para reduzir custo de memória). Os comandos de produção ficam na configuração do serviço no Railway;
  com `-B` o worker precisa ter uma única réplica.
- Azul quer dizer só "acima dos colegas" e tijolo só "abaixo", nunca mérito; verde e vermelho só no /admin.
- Processos e ética em ameixa: ter processo não é condenação.
- "Segue o partido" = votou igual à orientação em pelo menos metade das votações comparáveis.
- Faixa dos colegas = entre o 1º e o 3º quartil (percentil 25 a 75).
- Rankings são públicos; login só para acompanhar parlamentares.
- Cores que precisam mudar com o tema dentro de SVG vão por `style` (atributo SVG não lê variável CSS);
  escalas usam `color-mix` dos tokens.

## Comandos úteis

```bash
cd frontend && npx tsc --noEmit -p . && npx next build
```

```bash
cd backend && python -m pytest -q
```

No servidor de desenvolvimento (`next dev`), páginas com `Suspense` (`/rankings`, `/busca`) às vezes não
hidratam quando o painel do navegador está escondido; com `next start` e em produção funcionam.

## Ambiente local de teste (páginas com login)

Fora do repositório, em `C:\tmp\clareza-design\local\`:
- `seed.py` cria `local.db` (SQLite) com 12 parlamentares reais, votações, gastos e ética de exemplo
  e uma conta admin de teste; o e-mail e a senha ficam em `conta-teste.txt`.
- `api.cmd` sobe a API em `localhost:8000` com esse banco; `web.cmd` sobe o site em `localhost:3000` apontando para ela.
  No app, `api-teste` e `web-teste` no `.claude/launch.json`.
