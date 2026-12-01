# Clareza no Voto

Ficha pública de cada político brasileiro, montada a partir de dados abertos oficiais: gastos da cota
parlamentar, presença, votações, fidelidade ao partido, emendas, financiamento de campanha e processos.

**No ar:** https://clareza-no-voto.up.railway.app · API: https://clareza-no-voto-api.up.railway.app/docs

Hoje são **66.354 políticos** no banco: os 513 deputados federais, os 81 senadores e cerca de 65 mil
vereadores eleitos em 2024 (importados do TSE).

## O que dá para fazer

- **Buscar** qualquer parlamentar ou vereador por nome, partido, estado ou município, com filtro enquanto digita.
- **Ler a ficha**: gastos por categoria e fornecedor, presença em plenário, votações nominais, quanto segue a
  orientação do partido, emendas pagas, quem financiou a campanha, processos e casos no Conselho de Ética.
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
| CNJ DataJud | processos judiciais | `sync_processos` |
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
39 e 38 (antes, 25 e 4), e 1 dos 160 totais anuais negativo ([método, JSON bruto e o caso](docs/measurements/README.md)).

## Decisões

- **Comparar com os colegas, sem dar nota.** Azul quer dizer só "acima dos colegas" e tijolo só "abaixo",
  nunca bom ou ruim. Verde e vermelho ficam só no admin.
- **Ter processo não é condenação.** Processos e ética aparecem em ameixa, sem tom de alerta.
- **"Segue o partido"** = votou igual à orientação em pelo menos metade das votações comparáveis.
- **Rankings são públicos**; a conta só serve para acompanhar parlamentares.
- **O site lê só do próprio banco.** As fontes oficiais são consultadas pelos jobs, nunca durante uma visita:
  uma fonte fora do ar atrasa a atualização, mas não derruba a ficha.

As decisões de arquitetura, com contexto, alternativas descartadas e consequências, estão em
[`docs/adr/`](docs/adr/README.md): chave natural para deduplicar gastos, valor do gasto pelo documento
menos a glosa, mediana e percentil sem nota composta, e o agendador do Celery dentro do worker.

## Como rodar

Precisa de Docker, Node 20 e Python 3.12.

```bash
cp .env.example .env
# no .env, para os contêineres do docker compose:
#   DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/clareza_no_voto
#   REDIS_URL=redis://redis:6379/0
#   SECRET_KEY=<qualquer texto longo>
npm install
npm run dev                   # sobe PostgreSQL, Redis, API (:8000), worker e o frontend (:3000)
npm run db:migrate            # em outro terminal, na primeira vez
```

Para carregar dados sem esperar o agendador, há scripts em `scripts/` (por exemplo
`python scripts/sync_deputados_local.py` e `python scripts/sync_gastos_local.py`).

## Testes

```bash
cd backend && pip install -r requirements.txt && python -m pytest -q
cd frontend && npx tsc --noEmit -p . && npm run build
```

O backend tem 190 testes (SQLite assíncrono em memória; as APIs externas são simuladas com `pytest-httpx`). O workflow `.github/workflows/validate-data.yml` roda os testes e o build a cada PR.

## Limitações conhecidas

- **Dois lançamentos iguais no mesmo dia viram um.** A chave natural dos gastos (ADR 001) junta lançamentos com a
  mesma data, valor e CNPJ; na amostra, um deputado tem total de 2024 diferente do da Câmara por isso
  ([medição de 01/12](docs/measurements/README.md)).
- O frontend não tem testes automatizados; as telas foram conferidas no navegador nos dois temas e a 375 px.
- O lint do frontend tem 13 erros antigos (`react-hooks/set-state-in-effect`).
- O CI está parado por falta de orçamento do GitHub Actions.

## Estrutura

```
backend/    API FastAPI, modelos, serviços, jobs Celery, migrações, testes
frontend/   Next.js (App Router), componentes, tokens do sistema de design
mcp_server/ servidor MCP local que consulta a API
scripts/    cargas manuais para o ambiente local
docs/       decisões de arquitetura (adr/), planos, auditoria de produção, MCP
```
