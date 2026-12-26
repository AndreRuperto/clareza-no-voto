# Clareza no Voto

Ficha pública de cada político brasileiro, montada a partir de dados abertos oficiais: gastos da cota
parlamentar, presença, votações, fidelidade ao partido, emendas e financiamento de campanha.

**No ar:** https://clareza-no-voto.up.railway.app · API: https://clareza-no-voto-api.up.railway.app/docs

Desenvolvido com apoio de assistentes de IA (Claude Code). A arquitetura, as decisões registradas nos [ADRs](docs/adr/), a revisão do código e os testes são meus.

Hoje são **66.354 políticos** no banco: os 513 deputados federais, os 81 senadores e cerca de 65 mil
vereadores eleitos em 2024 (importados do TSE).

## O que dá para fazer

- **Buscar** qualquer parlamentar ou vereador por nome, partido, estado ou município, com filtro enquanto digita.
- **Ler a ficha**: gastos por categoria e fornecedor, presença em plenário, votações nominais, quanto segue a
  orientação do partido, planos de emendas Pix (transferências especiais), quem financiou a campanha e casos no Conselho de Ética.
- **Comparar nos rankings** (`/rankings`), sempre com a mediana e a faixa dos colegas (percentil 25 a 75) ao lado.
- **Acompanhar** parlamentares com uma conta e ver o que mudou num feed.
- **Administrar a sincronização** (`/admin/sincronizacao`): cada fonte com última execução, erros e botão para rodar de novo.

## Arquitetura

```mermaid
flowchart LR
  subgraph Fontes oficiais
    C[Câmara<br/>dadosabertos]
    S[Senado<br/>dadosabertos e CEAPS]
    T[TSE<br/>candidatos, eleitos,<br/>prestação de contas]
    G[Transferegov<br/>emendas]
    J[CNJ DataJud<br/>processos]
    I[IBGE<br/>indicadores]
  end
  subgraph Railway
    W[Worker Celery + beat<br/>21 jobs de coleta]
    R[(Redis<br/>fila)]
    P[(PostgreSQL)]
    A[API FastAPI<br/>async, SQLAlchemy 2]
    F[Frontend Next.js 16<br/>React 19, Tailwind 4]
  end
  C & S & T & G & J & I --> W
  W <--> R
  W --> P
  A --> P
  F --> A
  M[Servidor MCP local<br/>Claude Code e Codex] --> A
```

- **Coleta** (`backend/app/workers/`): um job por fonte e por assunto (`sync_gastos.py`, `sync_votacoes.py`,
  `sync_eleitos_tse.py`…). Os jobs são idempotentes: rodar de novo atualiza no lugar em vez de duplicar.
  O agendador do Celery roda dentro do worker (`-B`), para não pagar um serviço a mais no Railway.
- **API** (`backend/app/api/routes/`, `backend/app/services/`): FastAPI assíncrona; a regra de negócio fica
  nos serviços (rankings, ficha, indicadores do mandato, qualidade de dados), não nas rotas.
- **Banco**: PostgreSQL com migrações Alembic (`backend/alembic/`), 16 modelos em `backend/app/models/`.
- **Frontend** (`frontend/`): Next.js com App Router. O sistema de design "Tinta, papel e marca-texto"
  tem tema claro e escuro, contraste medido nos dois e a prancha de identidade em
  https://claude.ai/artifact/B2duvhFFMxf54K8eRzyHhS.
- **MCP** (`mcp_server/`): deixa Claude Code e Codex consultarem a API. Ver [docs/MCP.md](docs/MCP.md).

## Fontes de dados

| Fonte | O que vem dela | Job |
|---|---|---|
| Câmara dos Deputados (`dadosabertos.camara.leg.br/api/v2`) | deputados, cota parlamentar, presença, votações, orientação dos partidos, redes sociais | `sync_camara`, `sync_gastos`, `sync_presenca`, `sync_votacoes`, `sync_orientacoes` |
| Senado (`legis.senado.leg.br/dadosabertos` e CEAPS) | senadores, despesas, presença, votações | `sync_senado`, `sync_gastos_senado`, `sync_presenca_senado`, `sync_votacoes_senado` |
| TSE (`cdn.tse.jus.br`, `dadosabertos.tse.jus.br`, DivulgaCandContas) | eleitos e candidatos, financiamento de campanha, redes sociais, fotos | `sync_eleitos_tse`, `sync_vereadores_tse`, `sync_financiamento*`, `sync_campanha_tse` |
| Transferegov | emendas parlamentares | `sync_emendas` |
| CNJ DataJud | processos judiciais, só os em que uma parte tem o CPF do parlamentar (a base pública não traz as partes, então hoje nenhum aparece) | `sync_processos` |
| Câmara / Conselho de Ética | representações e casos de ética | `sync_etica` |
| IBGE (API de agregados v3) | indicadores dos estados | `sync_indicadores` |

## Qualidade de dados: o caso do sinal trocado

Em 2026, **469 dos 638 parlamentares apareciam com gasto total negativo** no ano. A causa estava
na fonte: a API da Câmara publica `valorLiquido` com o sinal trocado em boa parte das despesas (uma nota de
R$ 589 sem glosa sai como `-589`).

A correção (`backend/app/workers/sync_gastos.py`, função `valor_gasto`):

- o valor passa a ser `valorDocumento - valorGlosa`, e o sinal vem do documento;
- o documento só é negativo de verdade em compensação de bilhete aéreo, e esse caso continua negativo;
- um job de correção regrava no lugar os lançamentos antigos e apaga as cópias negativas que não existem na Câmara;
- os casos estão nos testes de `backend/tests/test_gastos_sinal.py`, incluindo o caso real da API.

Medição em produção em 01/12/2026, depois do job de correção: numa amostra fixa de 40 deputados, 2024 e 2025 completos para
39 e 38 (antes, 25 e 4). Dos 160 totais anuais da amostra, 1 ainda saía negativo: Carlos Gomes, 2024, −R$ 2.826 contra
R$ 6,40 na Câmara ([método, JSON bruto e o caso](docs/measurements/README.md)). A causa era outra, descrita abaixo.

## Qualidade de dados: lançamentos iguais que viravam um

A deduplicação dos gastos usava a chave `(data, valor, CNPJ)` ([ADR 001](docs/adr/001-chave-natural-para-deduplicar-gastos.md)),
porque a importação não guardava um identificador. O Carlos Gomes tinha três passagens de R$ 1.469,95 no mesmo dia, e
a chave juntava as três. Numa amostra de 9 deputados em 2024, essa chave juntava 191 de 2.608 lançamentos reais (7%).

A API da Câmara manda `codDocumento`, `codLote`, `parcela` e `numDocumento`. Eles sozinhos também não bastam: a
compensação de uma passagem sai com o mesmo código do bilhete, e há lançamentos idênticos em tudo. A chave nova
([ADR 005](docs/adr/005-gastos-identificados-pelo-lancamento-da-camara.md)) é o hash do que a Câmara publica mais o número
da ocorrência, com restrição única no banco; o reprocesso atualiza no lugar, numa transação por deputado e ano, sem
a ficha zerar no meio. Se a Câmara devolver uma resposta vazia, ou sem mais de 20% do ano já gravado, nada é apagado
e o job termina pedindo revisão. Os casos reais estão em `backend/tests/test_gastos_lancamento.py`.

O reprocesso de 2023 a 2026 rodou em produção em 06/12/2026 (104 de 104 lotes, sem erro) e pegou mais dois problemas: a
Câmara passou a mandar `codDocumento` como UUID em 2025, maior que a coluna, e linhas antigas com CNPJ vazio não eram
reconhecidas e ficavam ao lado das novas (2.592 duplicatas, R$ 2,7 milhões). Depois das correções, nenhuma linha da
Câmara desde 2023 ficou sem o identificador novo. Na amostra fixa de 40 deputados, 2024 e 2026 completos para os 40,
**nenhum total anual negativo** e o Carlos Gomes em 2024 com R$ 6,40, igual à Câmara
([medição](docs/measurements/README.md)).

## Testes de dados que falham a rotina

O job não termina como "sucesso" se o que ficou gravado não fecha com a fonte. As checagens rodam depois de gravar,
e a falha aparece no painel `/admin/sincronizacao` como "REVISAR ...", com a execução marcada como parcial:

- **Total anual negativo** de um deputado (só a compensação de uma passagem, sem o bilhete, por exemplo).
- **Contagem gravada diferente da resposta da Câmara** para o deputado e o ano (`DadosInconsistentes`).
- **Resposta vazia ou queda de mais de 20%** do ano: nada é apagado (`QuedaSuspeita`).
- **Frescor**, último passo da rotina diária: gasto da Câmara mais novo com mais de 45 dias, ou votação e presença
  com mais de 60, viram erro ("Conferir se os dados de hoje chegaram"). Os limites cobrem o atraso da Câmara para
  lançar despesas e o recesso.

## Decisões

- **Comparar com os colegas, sem dar nota.** Azul quer dizer só "acima dos colegas" e tijolo só "abaixo",
  nunca bom ou ruim. Verde e vermelho ficam só no admin.
- **Ter processo não é condenação.** Processos e ética aparecem em ameixa, sem tom de alerta.
- **Nem todo registro de ética vem de fonte oficial.** Parte entrou por uma carga em lote, com fontes de imprensa,
  e ainda não foi conferida um a um. Esses registros saem da API com `conferido: false` e aparecem na ficha com o
  selo "Não conferido" ([ADR 008](docs/adr/008-etica-de-carga-em-massa-rotulada-nao-oculta.md)).
- **"Segue o partido"** = votou igual à orientação em pelo menos metade das votações comparáveis.
- **Rankings são públicos**; a conta só serve para acompanhar parlamentares.
- **O site lê só do próprio banco.** As fontes oficiais são consultadas pelos jobs, nunca durante uma visita:
  uma fonte fora do ar atrasa a atualização, mas não derruba a ficha.

As decisões de arquitetura, com contexto, alternativas descartadas e consequências, estão em
[`docs/adr/`](docs/adr/README.md): valor do gasto pelo documento menos a glosa, mediana e percentil sem nota
composta, o agendador do Celery dentro do worker, gastos identificados pelo lançamento da Câmara (que substituiu a
chave natural da ADR 001) e o critério de gasto fora do padrão: entre as 1% maiores da mesma categoria, na mesma Casa
e no mesmo ano ([ADR 006](docs/adr/006-gastos-fora-do-padrao-pelo-percentil-99.md)).

## Como rodar

Precisa de Docker, Node 22 e Python 3.12.

```bash
cp .env.example .env          # os valores do exemplo já servem para o docker compose
npm install && npm --prefix frontend install
npm run dev                   # sobe PostgreSQL, Redis, API (:8000), worker e o frontend (:3000)
```

Na primeira vez, em outro terminal, com os contêineres de pé:

```bash
npm run db:migrate            # alembic upgrade head dentro do contêiner da API
npm run db:seed               # 4 parlamentares de exemplo com votos, presenças e gastos; confere a ficha
```

O seed (`backend/scripts/seed_demo.py`) não acessa nenhuma fonte externa e pode rodar de novo sem duplicar. Para
dados reais, há scripts em `scripts/` (por exemplo `python scripts/sync_deputados_local.py` e
`python scripts/sync_gastos_local.py`), ou os jobs do painel `/admin/sincronizacao`.

## Testes

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest -q
cd backend && pip install ruff==0.17.6 && ruff check .          # lint do back-end (regras no pyproject.toml)
cd frontend && npx tsc --noEmit -p . && npm test && npm run build
cd frontend && npm run lint                                     # ESLint
cd frontend && NEXT_PUBLIC_API_URL=http://api.teste npm run build && npx playwright test   # smoke da busca
```

Quantos testes existem hoje (contagem de 26/12/2026, tirada dos próprios comandos):

| Parte | Testes | Como contar |
| --- | --- | --- |
| Back-end (pytest) | 388, em 43 arquivos | `cd backend && python -m pytest --collect-only -q` |
| Front-end (Vitest) | 69, em 17 arquivos | `cd frontend && npx vitest list` |
| Smoke (Playwright) | 8 (4 cenários, no desktop e no celular) | `cd frontend && npx playwright test --list` |

Dois testes do back-end precisam de um Redis (`TEST_REDIS_URL=redis://...`); sem ele, aparecem como pulados. No CI
eles rodam, e com o Redis ligado os testes de login também usam o limite guardado no Redis.

O frontend tem testes com Vitest e Testing Library (`src/**/*.test.ts(x)`: busca por estado, cargos, votações, tokens,
mensagens de erro e renovação do token na API, formulário de login e cadastro, as abas da ficha separando falha de consulta de resposta vazia, e o papel da parte nos processos) e um smoke com Playwright
(`e2e/busca.spec.ts`), que roda a busca no build de produção, no desktop e num celular, com a API simulada por
`page.route`. Por isso não precisa do back-end.

Os testes do backend usam SQLite assíncrono em memória, e as APIs externas são simuladas. Para rodar os mesmos testes
num Postgres, aponte `TEST_DATABASE_URL=postgresql+asyncpg://...` para um banco vazio. O CI
(`.github/workflows/validate-data.yml`) roda a cada PR e push na `main`: o lint (ruff e ESLint), os testes no SQLite
(com um Redis de serviço), os testes, o build e o smoke do frontend e, num
PostgreSQL 16 de verdade, as migrações (sobe todas num banco vazio, confere com `alembic check` que batem com os modelos,
desce tudo até a base, sobe de novo e roda o seed com conferência) e a suíte inteira de novo. A `main` é protegida por um
ruleset do GitHub: só entra o que passou nos jobs `backend`, `migracoes` e `frontend`, com a branch atualizada em
relação à `main`, sem exceção para administradores; force push e exclusão da `main` também são bloqueados.

A API da ficha (`/politicos/{id}/...`) devolve 404 para id que não existe e 422 para parâmetro que a rota não conhece,
em todas as rotas, por uma dependência comum (há teste que quebra se uma rota nova ficar sem ela). Sem token, as rotas
autenticadas respondem 401. O login bloqueia depois de 5 senhas erradas para o mesmo e-mail ou 20 falhas do mesmo IP
em 15 minutos; o contador fica no Redis da fila do Celery, então vale para todas as réplicas e sobrevive a reinício. Se
o Redis não responder, o limite volta para a memória do processo até ele voltar (`backend/app/core/limite_login.py`).

## Limitações conhecidas

- Algumas despesas do Senado vêm com a data digitada errada (anos como 202, 204 ou 1965, ou dias que ainda não
  chegaram). A ficha mostra a data como o Senado publicou, avisa que está errada e conta a despesa no ano que o Senado
  informa; os indicadores por período também as contam pelo ano informado.
- Os testes do frontend cobrem a lib, o formulário de login e a busca; as outras telas foram conferidas no navegador,
  nos dois temas e a 375 px.

## Estrutura

```
backend/    API FastAPI, modelos, serviços, jobs Celery, migrações, testes
frontend/   Next.js (App Router), componentes, tokens do sistema de design
mcp_server/ servidor MCP local que consulta a API
scripts/    cargas manuais para o ambiente local
docs/       decisões de arquitetura (adr/), planos, auditoria de produção, MCP
```
