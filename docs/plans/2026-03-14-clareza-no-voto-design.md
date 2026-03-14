# Clareza no Voto — Design Document

## Visao Geral

Plataforma web responsiva que unifica dados de politicos federais brasileiros (deputados, senadores, presidente) numa experiencia acessivel ao cidadao comum. Combina tres pilares:

1. **Agregador inteligente** — Perfil unificado do politico com dados de multiplas fontes
2. **Avaliador de impacto** — Cruza acoes dos politicos com indicadores reais (educacao, saude, economia)
3. **Verificador de promessas** — Rastreia promessas de campanha vs. acoes no mandato

### Publico-alvo
Cidadao comum brasileiro. Interface simples, linguagem acessivel, foco em resumos visuais.

### Escopo MVP (Fase 1)
- Deputados federais (513)
- Senadores (81)
- Presidente / ex-presidentes

### Fase 2 (futuro)
- Governadores
- Candidatos a presidencia

---

## Arquitetura

```
+-------------------------------------+
|         Next.js (Frontend)          |
|  Landing publica + App autenticado  |
+-----------------+-------------------+
                  |
+-----------------v-------------------+
|         FastAPI (Backend)           |
|  REST API + Auth + Business Logic   |
+---------+--------------+-----------+
          |              |
+---------v----+  +------v-----------+
|  PostgreSQL  |  |      Redis       |
|  (dados)     |  | (cache APIs ext.)|
+--------------+  +------------------+
          |
+---------v---------------------------+
|       Workers (Jobs agendados)      |
|  Coleta: Camara, Senado, TSE,       |
|  Portal Transparencia, IBGE, INEP   |
+-------------------------------------+
```

---

## Telas e Navegacao

### Landing Page (publica, sem login)

- **Hero** — Titulo forte, barra de busca central por nome de politico
- **Destaques** — Cards com dados chamativos (top gastador, mais faltas, votacao polemica)
- **Como funciona** — 3 passos visuais
- **Previa de perfil** — Perfil resumido de exemplo com CTA para criar conta
- **Footer** — Sobre, fontes de dados, metodologia

### App autenticado (apos login)

#### 1. Dashboard comparativo
- Rankings dinamicos: mais gastadores, mais faltosos, alinhamento com governo
- Filtros: estado, partido, casa (Camara/Senado), periodo
- Graficos simples (barras, donuts)

#### 2. Perfil do politico (ficha completa)
- Header: foto, nome, partido, estado, mandato atual
- Abas:
  - **Votacoes** — como votou, com resumo em linguagem simples
  - **Gastos** — CEAP detalhado, graficos por categoria, alertas de gastos atipicos
  - **Presenca** — frequencia em sessoes e comissoes
  - **Promessas** — promessas de campanha vs. acoes (curadoria)
  - **Impacto** — indicadores da regiao cruzados com projetos que apoiou
  - **Etica** — apontamentos, processos, investigacoes

#### 3. Feed de atividades
- Timeline cronologica dos politicos seguidos
- Cada item: o que aconteceu, quando, link pra fonte
- Filtro por tipo de atividade

---

## Modelos de Dados (PostgreSQL)

### Politico
- id, nome, nome_social, foto_url, data_nascimento, cpf
- cargo_atual (deputado/senador/presidente), partido, estado (UF)
- legislatura, data_inicio_mandato, data_fim_mandato
- id_externo_camara, id_externo_senado, id_externo_tse

### Votacao
- id, proposicao_id, data, descricao, resumo_simples
- resultado (aprovado/rejeitado), casa (camara/senado)

### VotoPolitico
- id, politico_id, votacao_id, voto (sim/nao/abstencao/ausente)

### Gasto
- id, politico_id, data, valor, categoria
- fornecedor, cnpj_fornecedor, documento_url
- flag_atipico (boolean)

### Presenca
- id, politico_id, sessao_id, data, presente (boolean), justificativa

### Promessa
- id, politico_id, texto, categoria (saude/educacao/economia/seguranca...)
- fonte_url, data_promessa, status (cumprida/em_andamento/descumprida/impossivel_avaliar)
- verificado_por, data_verificacao

### IndicadorImpacto
- id, nome (IDEB/IDH/leitos_SUS/PIB_per_capita...), valor, ano
- uf, municipio (nullable), fonte

### ApontamentoEtico
- id, politico_id, tipo (processo/investigacao/condenacao/absolvicao)
- descricao, fonte_url, data, status (em_andamento/concluido)
- verificado_por, data_verificacao

### Usuario
- id, email, senha_hash, nome, provider_social (google/github/apple)
- politicos_seguidos (relacao many-to-many)

---

## API Backend (FastAPI)

### Auth
- POST /auth/register
- POST /auth/login
- POST /auth/social/{provider}
- POST /auth/refresh

### Politicos
- GET /politicos (listagem com filtros)
- GET /politicos/{id} (perfil completo)
- GET /politicos/{id}/votacoes
- GET /politicos/{id}/gastos
- GET /politicos/{id}/presenca
- GET /politicos/{id}/promessas
- GET /politicos/{id}/indicadores
- GET /politicos/{id}/etica

### Rankings / Dashboard
- GET /rankings/gastos
- GET /rankings/presenca
- GET /rankings/alinhamento

### Feed
- GET /feed
- POST /seguir/{politico_id}
- DELETE /seguir/{politico_id}

### Landing (publico)
- GET /destaques
- GET /busca?q={nome}

### Admin / Curadoria
- POST /admin/promessas
- POST /admin/etica

### Workers (jobs agendados)
- Sync Camara — diario
- Sync Senado — diario
- Sync TSE — mensal
- Sync Indicadores — mensal (IBGE/INEP/IPEA)
- Detector de gastos atipicos — semanal

---

## Stack Tecnologica

| Camada   | Tecnologia                          |
|----------|-------------------------------------|
| Frontend | Next.js 14+, TypeScript, Tailwind CSS, shadcn/ui |
| Backend  | FastAPI, SQLAlchemy, Alembic, Celery |
| Auth     | JWT + OAuth2 (Google, GitHub, Apple) |
| Banco    | PostgreSQL (Railway)                |
| Cache    | Redis (Railway)                     |
| Jobs     | Celery + Redis como broker          |
| Deploy   | Railway (backend) + Vercel (frontend) |

---

## Estrutura do Repositorio

```
clareza-no-voto/
├── frontend/                # Next.js
│   ├── src/
│   │   ├── app/             # App Router (pages)
│   │   ├── components/      # Componentes React
│   │   ├── lib/             # Helpers, API client
│   │   └── styles/          # Tailwind / CSS
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/             # Rotas FastAPI
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Logica de negocio
│   │   ├── workers/         # Jobs de sincronizacao
│   │   └── core/            # Config, auth, database
│   ├── alembic/             # Migracoes do banco
│   ├── requirements.txt
│   └── pyproject.toml
├── docker-compose.yml
├── .env.example             # Template de variaveis
├── .gitignore
└── README.md
```

---

## Fontes de Dados

- **Camara dos Deputados API** — dadosabertos.camara.leg.br
- **Senado Federal API** — legis.senado.leg.br/dadosabertos
- **TSE** — dados eleitorais, patrimonio declarado
- **Portal da Transparencia** — portaldatransparencia.gov.br
- **IBGE/IPEA/INEP** — indicadores de impacto
- **Curadoria editorial** — promessas de campanha, avaliacoes eticas

---

## Projetos de Referencia

- [Ranking dos Politicos](https://politicos.org.br/) — rankings e avaliacao
- [Serenata de Amor](https://github.com/okfn-brasil/serenata-de-amor) — auditoria de gastos com IA
- [Parlametria](https://parlametria.org.br/) — perfil parlamentar
- [Poder do Voto](https://www.poderdovoto.org/) — acompanhamento de votacoes
- [Atlas Politico](http://atlaspolitico.com.br/) — mapeamento ideologico
