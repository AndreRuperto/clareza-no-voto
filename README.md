# Clareza no Voto

[![CI](https://github.com/AndreRuperto/clareza-no-voto/actions/workflows/validate-data.yml/badge.svg)](https://github.com/AndreRuperto/clareza-no-voto/actions/workflows/validate-data.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green.svg)](LICENSE)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)

Ficha pública de cada político brasileiro, montada a partir de dados abertos oficiais: gastos da cota
parlamentar, presença, votações, fidelidade ao partido, emendas e financiamento de campanha.

**No ar:** https://clareza-no-voto.up.railway.app · API: https://clareza-no-voto-api.up.railway.app/docs

Desenvolvido com apoio de assistentes de IA (Claude Code). A arquitetura, as decisões registradas nos [ADRs](docs/adr/), a revisão do código e os testes são meus.

![Página inicial do Clareza no Voto, com a busca por parlamentar e a escolha do estado](docs/imagens/inicio.webp)

São **mais de 66 mil políticos** no banco: 513 deputados federais, 81 senadores, 58.399 vereadores, 5.528 prefeitos, 1.059
deputados estaduais e distritais, 27 governadores e ex-parlamentares (contagem da API em 29/12/2026).

## O que dá para fazer

- **Buscar** qualquer parlamentar ou vereador por nome, partido, estado ou município, com filtro enquanto digita.
- **Ler a ficha**: gastos por categoria e fornecedor, presença em plenário, votações nominais, quanto segue a
  orientação do partido, planos de emendas Pix (transferências especiais), quem financiou a campanha e casos no Conselho de Ética.
  Cada votação diz o que estava em jogo, com link para a fonte.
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
    W[Cron de hora em hora<br/>21 jobs de coleta]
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
  Em produção, um Cron do Railway confere de hora em hora o que está devido, sem worker ligado o dia todo (ADR 014).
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
| Transferegov | emendas parlamentares, coletadas uma vez por semana fora do servidor, porque a fonte recusa o acesso do Railway ([ADR 012](docs/adr/012-emendas-coletadas-pelo-pc.md)) | `importar_emendas` |
| CNJ DataJud | processos judiciais, só os em que uma parte tem o CPF do parlamentar (a base pública não traz as partes, então hoje nenhum aparece) | `sync_processos` |
| Câmara / Conselho de Ética | representações e casos de ética | `sync_etica` |
| IBGE (API de agregados v3) | indicadores dos estados | `sync_indicadores` |

## Qualidade de dados

Dado oficial também vem errado. Dois casos achados e corrigidos nos gastos da Câmara:

- **Sinal trocado:** 469 dos 638 parlamentares apareciam com gasto total negativo em 2026, porque a API publica o valor
  líquido com o sinal invertido em boa parte das despesas.
- **Lançamentos iguais que viravam um:** a chave antiga juntava despesas legítimas do mesmo dia e valor. Numa amostra de
  9 deputados, sumiam 191 de 2.608 lançamentos (7%).

Depois das correções, nenhum total anual ficou negativo na amostra fixa de 40 deputados (2024 e 2026). A rotina também
não termina como sucesso se o que gravou não fecha com a fonte. Os casos, as medições e as checagens estão em
[docs/QUALIDADE-DE-DADOS.md](docs/QUALIDADE-DE-DADOS.md).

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
composta, a rotina diária por Cron, gastos identificados pelo lançamento da Câmara (que substituiu a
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
python -m venv .venv                                            # uma vez, na raiz, com Python 3.12
source .venv/bin/activate                                       # no Windows: .venv\Scripts\activate
cd backend && pip install -r requirements-dev.txt && python -m pytest -q   # fora do ambiente do projeto, os testes param e dizem o comando
cd backend && pip install ruff==0.17.6 && ruff check .          # lint do back-end (regras no pyproject.toml)
cd frontend && npx tsc --noEmit -p . && npm test && npm run build
cd frontend && npm run lint                                     # ESLint
cd frontend && NEXT_PUBLIC_API_URL=http://api.teste npm run build && npx playwright test   # smoke da busca
```

Quantos testes existem hoje (contagem de 29/12/2026, tirada do CI):

| Parte | Testes | Como contar |
| --- | --- | --- |
| Back-end (pytest) | 463, em 49 arquivos | `cd backend && python -m pytest --collect-only -q` |
| Front-end (Vitest) | 119, em 27 arquivos | `cd frontend && npx vitest list` |
| Smoke (Playwright) | 8 (4 cenários, no desktop e no celular) | `cd frontend && npx playwright test --list` |

O CI roda o lint, os testes em SQLite e em PostgreSQL 16, as migrações na ida e na volta, o build e o smoke. A `main`
só aceita o que passou nele. Detalhes em [docs/TESTES.md](docs/TESTES.md).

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

## Contribuindo

Achou um dado errado, um político faltando ou tem uma ideia de melhoria? **Abra uma issue** — é o canal
principal do projeto:

- **Dado errado ou desatualizado**: [abra uma issue](https://github.com/AndreRuperto/clareza-no-voto/issues/new)
  com o link da ficha e, se tiver, a fonte oficial que mostra o valor certo. Como tudo aqui vem de dados
  abertos oficiais, a correção costuma ser na coleta ou no tratamento — e o caso vira teste.
- **Ideia ou melhoria**: descreva o problema que você quer resolver antes da solução; ajuda a decidir se
  entra no escopo.
- **Pull request**: bem-vindo. Rode os testes da parte que você mexeu (comandos na seção de testes acima)
  e deixe o CI verde — a `main` só aceita o que passou nele. Para mudança grande, abra uma issue antes
  para alinhar a direção.

Se o projeto te ajudou a fiscalizar alguém, uma estrela ⭐ ajuda outras pessoas a encontrá-lo.
