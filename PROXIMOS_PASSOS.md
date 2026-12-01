# Próximos passos

Atualizado em 18/11/2026 · branch `feat/erros-e-tokens`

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
- O lint tem 13 erros antigos (`react-hooks/set-state-in-effect`) em várias páginas; não foram mexidos.

## Próximos passos

- [ ] **01/12: gastos de 2025 ainda incompletos** (mesma amostra de 40): 2023 39/40 (mediana R$ 443 mil), 2024 37/40
      (R$ 351 mil), **2025 20/40 (R$ 24 mil)**, 2026 40/40. A Câmara tem de 300 a 600 lançamentos de 2025 para os que
      faltam: o job pulava em silêncio a consulta que falhava. PR #51: tenta 3 vezes e o job passa a terminar com erro
      listando quem ficou sem dados. André rodou o job de correção em 01/12; medir de novo.
      Testes que já falham na `main`: `test_worker_runtime::test_celery_redis_transport_accepts_installed_client`
      e `test_data_quality::test_elected_import_scope_preview_limit_and_rerun`.
- [ ] **Gastos da Câmara de 2024 e 2025 incompletos em produção** (medido em 24/11/2026, amostra de 40
      deputados): 2025 tem dados para 22, com mediana de R$ 4 mil, contra cerca de R$ 400 mil dos outros
      anos; 2024 tem dados para 31. O sinal já está certo (nenhum deputado com total negativo). Rodar o job
      de correção até o fim e medir de novo. README da raiz no PR #49.
- [ ] **Rodar uma vez o job "Corrigir sinal dos gastos da Câmara"** em
      https://clareza-no-voto.up.railway.app/admin/sincronizacao (cerca de 1 h). Até lá, os gastos de
      2023 a 2025 dos deputados continuam negativos no site.
- [ ] Rodar de novo o job depois do deploy do #39 (a rodada anterior falhou em 2023).
- [ ] Conferir a página de erro (`error.tsx`) quando um erro de verdade acontecer: ela não foi vista no navegador, só a 404 e a de ficha inexistente, que usam o mesmo componente.
- [ ] Recalcular `flag_atipico` dos gastos depois da correção de sinal, se o cálculo usa o valor.
- [ ] Remover `leaflet`, `react-leaflet` e `@types/leaflet` do `package.json` (o mapa Leaflet saiu no #37).
- [ ] Imagem de compartilhamento com a fonte Archivo (hoje usa a fonte padrão do gerador).
- [ ] Corrigir os 13 erros antigos de lint (`set-state-in-effect`).
- [ ] CI do GitHub não roda por falta de orçamento do Actions: liberar ou trocar.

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
