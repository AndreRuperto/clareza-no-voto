---
name: brazilian-gov-api
description: Reference guide for Brazilian government open data APIs (Camara dos Deputados, Senado Federal, Portal da Transparencia, TSE). Use when implementing data fetching, creating services, or integrating with government data sources.
---

# Brazilian Government Open Data APIs

Use this skill when working with Brazilian government data sources in the Clareza no Voto project. This covers endpoints, patterns, pagination, rate limits, and best practices.

---

## 1. Camara dos Deputados (Chamber of Deputies)

### Base URL
```
https://dadosabertos.camara.leg.br/api/v2
```

### Authentication
- **None required** — fully public API
- No API key needed

### Rate Limits
- No officially documented rate limit
- Best practice: **max 5 requests/second**, add 200ms delay between batch requests
- Max **100 items per page** (`itens` param, default 15)

### Response Formats
- JSON (default, `Accept: application/json`)
- XML (`Accept: application/xml`)
- CSV, XLSX, ODS (for bulk downloads only)

### Pagination Pattern
All list endpoints use:
```
?pagina=1&itens=100&ordem=ASC&ordenarPor=<field>
```
Response includes `links` array with `rel: "next"`, `rel: "last"` for navigation.

### Key Endpoints

#### Deputados (Deputies)
```
GET /deputados
  ?nome=&siglaUf=SP&siglaPartido=PT&idLegislatura=57&siglaSexo=M
  &dataInicio=2023-01-01&dataFim=2026-12-31

GET /deputados/{id}
GET /deputados/{id}/despesas      # Parliamentary expenses (cota parlamentar)
  ?ano=2025&mes=6&idLegislatura=57
GET /deputados/{id}/discursos     # Speeches (default: last 7 days)
GET /deputados/{id}/eventos       # Events participation
GET /deputados/{id}/frentes       # Parliamentary fronts
GET /deputados/{id}/historico     # Party changes, substitutions
GET /deputados/{id}/orgaos        # Committee memberships
GET /deputados/{id}/votacoes      # Voting record (NOT an official endpoint - use /votacoes/{id}/votos)
```

#### Votacoes (Voting Records)
```
GET /votacoes
  ?idProposicao=&idDeputado=&dataInicio=&dataFim=

GET /votacoes/{id}
GET /votacoes/{id}/votos          # Individual votes (sim/nao/abstencao/obstrucao)
GET /votacoes/{id}/orientacoes    # Party orientation for vote
```

#### Proposicoes (Bills & Propositions)
```
GET /proposicoes
  ?siglaTipo=PL&numero=&ano=2025&codTipo=&autor=&keywords=
  &dataInicio=&dataFim=&dataApresentacaoInicio=&dataApresentacaoFim=
  &tramitacaoSenado=true/false

GET /proposicoes/{id}
GET /proposicoes/{id}/autores
GET /proposicoes/{id}/temas
GET /proposicoes/{id}/tramitacao   # Processing history
GET /proposicoes/{id}/votacoes
GET /proposicoes/{id}/relacionadas
```

Common `siglaTipo` values: `PL` (Projeto de Lei), `PEC` (Emenda Constitucional), `PLP` (Lei Complementar), `MPV` (Medida Provisoria), `PDL` (Decreto Legislativo), `RIC` (Requerimento de Informacao)

#### Partidos (Political Parties)
```
GET /partidos
  ?sigla=PT&idLegislatura=57

GET /partidos/{id}
GET /partidos/{id}/membros
GET /partidos/{id}/lideres
```

#### Eventos (Events / Sessions)
```
GET /eventos
  ?codTipoEvento=&idOrgao=&dataInicio=&dataFim=

GET /eventos/{id}
GET /eventos/{id}/deputados
GET /eventos/{id}/pauta           # Agenda items
GET /eventos/{id}/votacoes
```

#### Orgaos (Committees)
```
GET /orgaos
  ?sigla=&codTipoOrgao=

GET /orgaos/{id}
GET /orgaos/{id}/membros
GET /orgaos/{id}/votacoes
GET /orgaos/{id}/eventos
```

#### Frentes (Parliamentary Fronts)
```
GET /frentes?idLegislatura=57
GET /frentes/{id}
GET /frentes/{id}/membros
```

#### Legislaturas (Legislative Terms)
```
GET /legislaturas
GET /legislaturas/{id}
GET /legislaturas/{id}/mesa       # Directive board
GET /legislaturas/{id}/lideres
```

#### Blocos (Party Blocks / Coalitions)
```
GET /blocos?idLegislatura=57
GET /blocos/{id}
GET /blocos/{id}/partidos
```

#### Referencias (Reference Data)
```
GET /referencias/deputados/siglaUf       # Valid state codes
GET /referencias/proposicoes/siglaTipo   # Proposition types
GET /referencias/proposicoes/codTipo     # Proposition type codes
GET /referencias/tiposEvento             # Event types
GET /referencias/situacoesEvento         # Event statuses
GET /referencias/tiposOrgao              # Committee types
```

### Bulk Data Downloads
Pattern: `https://dadosabertos.camara.leg.br/arquivos/{categoria}/{formato}/{filename}`
Updated daily. Use for initial data load, then sync via API.

---

## 2. Senado Federal (Federal Senate)

### Base URL
```
https://legis.senado.leg.br/dadosabertos
```

### Authentication
- **None required** — fully public API

### Rate Limits
- No officially documented limit
- Best practice: **max 3 requests/second**
- Voting list endpoints: max period of **2 months** per request

### Response Formats
- JSON: append `.json` to URL or set `Accept: application/json`
- XML: default format
- CSV: append `.csv` to URL

### Key Endpoints

#### Senadores (Senators)
```
GET /senador/lista/atual.json              # Current senators
GET /senador/lista/legislatura/{leg}.json   # Senators by legislature
GET /senador/{code}.json                    # Senator details
GET /senador/{code}/autorias.json           # Authored legislation
GET /senador/{code}/relatorias.json         # Reported legislation
GET /senador/{code}/votacoes.json           # Voting record
GET /senador/{code}/discursos.json          # Speeches (default: last 30 days)
  ?dataInicio=YYYYMMDD&dataFim=YYYYMMDD
GET /senador/{code}/filiacoes.json          # Party affiliations
GET /senador/{code}/mandatos.json           # Mandates
GET /senador/{code}/cargos.json             # Positions held
GET /senador/{code}/comissoes.json          # Committee memberships
GET /senador/{code}/liderancas.json         # Leadership roles
```

#### Materias (Legislative Matters)
```
GET /materia/atualizadas.json              # Recently updated matters
GET /materia/tramitando.json               # Matters in progress
GET /materia/{type}/{number}/{year}.json   # Specific matter (e.g., PL/1234/2025)
GET /materia/{code}.json                   # Matter by code
GET /materia/{code}/votacoes.json          # Voting on matter
GET /materia/{code}/emendas.json           # Amendments
GET /materia/{code}/relatorias.json        # Reporting
GET /materia/{code}/textos.json            # Full texts
```

#### Votacoes (Voting / Plenary)
```
GET /plenario/lista/votacao/{startDate}/{endDate}.json
  # Period format: YYYYMMDD, max 2 months span
  # Example: /plenario/lista/votacao/20250401/20250430.json

GET /plenario/votacao/{sessionCode}/{votingCode}.json  # Specific vote details
GET /plenario/lista/orientacao/{startDate}/{endDate}.json  # Party orientations
```

#### Comissoes (Committees)
```
GET /comissao/lista/permanente.json        # Permanent committees
GET /comissao/lista/colegiado.json         # All collegiate bodies
GET /comissao/{code}.json                  # Committee details
GET /comissao/{code}/composicao.json       # Current members
GET /reuniaocomissao/{code}.json           # Committee meeting details
GET /agendareuniao/mes/{YYYYMM}.json       # Monthly schedule
```

#### Legislacao (Legislation)
```
GET /legislacao/lista                      # Search legislation
  ?sigla=&numero=&ano=&tipo=
```

---

## 3. Portal da Transparencia (Federal Transparency Portal)

### Base URL
```
https://api.portaldatransparencia.gov.br/api-de-dados
```

### Authentication
- **API key required** — register at https://portaldatransparencia.gov.br/api-de-dados/registrar
- Send as header: `chave-api-dados: <your-key>`

### Rate Limits
- **100 requests/minute** per API key
- HTTP 429 when exceeded

### Key Endpoints (relevant to project)
```
GET /despesas/por-orgao                    # Expenses by government body
GET /despesas/documentos                   # Expense documents
GET /emendas                               # Parliamentary amendments
GET /emendas/documentos                    # Amendment documents
GET /servidores                            # Public servants
GET /viagens                               # Official trips
GET /cartoes                               # Corporate cards
```

---

## 4. TSE (Electoral Court)

### Data Access
- **No REST API** — data is available as bulk CSV/ZIP downloads
- URL: `https://dadosabertos.tse.jus.br/dataset/`

### Key Datasets
- `candidatos-{year}` — Candidate registration data
- `resultados-{year}` — Election results
- `prestacao-de-contas-{year}` — Campaign finance
- `filiados` — Party membership rolls

### Best Practice
Download CSVs, parse, and store in local database. Update during election cycles.

---

## 5. IBGE, INEP, IPEA (Socioeconomic Data)

### IBGE (Statistics)
```
Base: https://servicodados.ibge.gov.br/api/v3
GET /agregados/{id}/periodos/{period}/variaveis/{var}?localidades=N6[{municipio}]
```

### IPEA Data
```
Base: http://www.ipeadata.gov.br/api/odata4
GET /ValoresSerie(SERCODIGO='{code}')
```

---

## Implementation Best Practices

### 1. Service Layer Pattern (FastAPI)
```python
# app/services/camara_api.py
class CamaraAPIService:
    BASE_URL = "https://dadosabertos.camara.leg.br/api/v2"

    async def get_deputados(self, **params) -> list[dict]:
        """Fetch with automatic pagination."""
        all_items = []
        params.setdefault("itens", 100)
        params.setdefault("pagina", 1)

        while True:
            response = await self.client.get(
                f"{self.BASE_URL}/deputados", params=params
            )
            data = response.json()
            all_items.extend(data["dados"])

            links = {l["rel"]: l["href"] for l in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

        return all_items
```

### 2. Celery Task Pattern for Sync
```python
# app/workers/tasks/sync_camara.py
@celery_app.task(bind=True, max_retries=3)
def sync_deputados(self):
    """Daily sync of deputy data."""
    try:
        service = CamaraAPIService()
        deputados = asyncio.run(service.get_deputados(idLegislatura=57))
        # upsert to database
    except httpx.HTTPStatusError as e:
        self.retry(countdown=60 * (self.request.retries + 1))
```

### 3. Error Handling
- **HTTP 400**: Invalid parameters — check query params
- **HTTP 404**: Resource not found — may be deactivated legislator
- **HTTP 429**: Rate limited (Transparencia only) — backoff and retry
- **HTTP 5xx**: Government servers are occasionally unstable — retry with exponential backoff

### 4. Date Formats
- Camara API: `YYYY-MM-DD` (ISO 8601)
- Senado API: `YYYYMMDD` (no separators) for URL path params
- Transparencia: `DD/MM/YYYY` (Brazilian format) for some endpoints

### 5. Legislature Reference
| Legislature | Period |
|---|---|
| 55 | 2015-2019 |
| 56 | 2019-2023 |
| 57 | 2023-2027 (current) |

### 6. Caching Strategy
- **Deputies/Senators list**: Cache 24h (Redis)
- **Voting records**: Cache 1h during session days, 24h otherwise
- **Expenses**: Cache 6h (updated daily)
- **Reference data**: Cache 7 days
- **Propositions**: Cache 1h (can change frequently during deliberation)

### 7. Common Gotchas
- Camara `despesas` defaults to last 6 months if no date params — always specify dates explicitly
- Senado voting endpoint max span is 2 months — split longer ranges into chunks
- Some Camara endpoints return empty `dados: []` instead of 404 for non-existent resources
- Senado XML wraps everything in deeply nested objects — always use `.json` suffix
- Deputy IDs are NOT stable across legislatures for the same person — use `cpf` or `nome` for cross-reference
- TSE candidate IDs differ from Camara/Senado IDs — maintain a mapping table
