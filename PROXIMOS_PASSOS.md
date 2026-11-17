# Próximos passos

Atualizado em 17/11/2026 · branch `feat/vereadores-prancha` (PR seguinte ao #37)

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
| este | `/vereadores` no padrão da prancha (passos 1 e 2, lista, ordenação) e legenda do mapa sem transbordar no celular |

## Estado atual

- Conferido no navegador, nos dois temas: home, rankings, ficha (todas as seções), busca, vereadores, login e cadastro.
- Contraste medido texto a texto nos dois temas (script em `C:\tmp\clareza-design\contraste.js`):
  nenhuma falha nas telas medidas.
- Não visto no navegador (exigem login): `/admin`, `/admin/dados`, `/admin/sincronizacao` e `/feed`.
- O lint tem 14 erros antigos (`react-hooks/set-state-in-effect`) em várias páginas; não foram mexidos.

## Próximos passos

- [ ] **Rodar uma vez o job "Corrigir sinal dos gastos da Câmara"** em
      https://clareza-no-voto.up.railway.app/admin/sincronizacao (cerca de 1 h). Até lá, os gastos de
      2023 a 2025 dos deputados continuam negativos no site.
- [ ] Conferir logado `/admin/sincronizacao`, `/admin`, `/admin/dados` e `/feed`, no claro, no escuro e no celular.
- [ ] Recalcular `flag_atipico` dos gastos depois da correção de sinal, se o cálculo usa o valor.
- [ ] `/feed` ("Acompanhando"), `/admin` e `/admin/dados` ainda no layout antigo (cores e fontes já são as novas).
- [ ] Remover `leaflet`, `react-leaflet` e `@types/leaflet` do `package.json` (o mapa Leaflet saiu no #37).
- [ ] Imagem de compartilhamento com a fonte Archivo (hoje usa a fonte padrão do gerador).
- [ ] Corrigir os 14 erros antigos de lint (`set-state-in-effect`).
- [ ] CI do GitHub não roda por falta de orçamento do Actions: liberar ou trocar.

## Decisões tomadas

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
