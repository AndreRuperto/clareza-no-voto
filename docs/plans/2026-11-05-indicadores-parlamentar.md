# Módulo "Indicadores do parlamentar" — spec

Data: 2026-11-05 · Status: proposta (nada implementado)

## Por que

O Ranking dos Políticos (ranking.org.br) resume cada parlamentar numa nota de 0 a 10. Desse total, 7,5 pontos
vêm de votar como o "Conselho de Leis" interno deles, cujos membros e critérios não são públicos. Os dados
não têm licença aberta nem API. A Clareza no Voto não deve importar essa nota. Pode fazer melhor com dados
que qualquer pessoa confere na fonte oficial.

## Princípios

1. **Sem nota única.** Cada indicador aparece sozinho, com o número bruto, a comparação com os pares
   (mesma Casa e mesmo período) e o link para a fonte. Nota composta embute pesos, e pesos são opinião.
2. **Comparação, não julgamento.** "Mais presente que 82% dos deputados" em vez de "bom". Cor e ícone mostram
   a posição na distribuição, não um valor moral.
3. **Rastreável.** Todo número abre a lista de registros que o formaram (sessões, notas fiscais, votos).
4. **A opinião é do cidadão.** O único lugar com posição política é o "Compare seu voto", e quem define a
   posição é o próprio usuário.
5. **Período explícito.** Seletor "Ano" / "Mandato atual". Com menos de 10 sessões, ou menos de 10 votos
   comparáveis, no período, aparece "Dados insuficientes" em vez de percentil.

## Indicadores

| # | Indicador | Cálculo | Fonte | Dado já existe? |
|---|---|---|---|---|
| 1 | Presença em plenário | sessões deliberativas presentes / sessões no período; faltas justificadas à parte | Câmara `/eventos` + `/eventos/{id}/deputados` (filtrar só plenário deliberativo); Senado `sync_presenca_senado` | Sim (`presencas`; o worker já filtra sessões deliberativas, tipos 110/112) |
| 2 | Uso da cota parlamentar | soma de `gastos.valor` no período / teto da cota da UF no período | Câmara `/deputados/{id}/despesas`; Senado CEAPS | Gastos sim. **Falta tabela de teto da CEAP por UF e ano** (Ato da Mesa) |
| 3 | Gastos fora do padrão | nº e valor de despesas com `flag_atipico` | derivado | Sim (`flag_atipico`). Documentar a regra que liga a flag |
| 4 | Fidelidade ao partido | votos iguais à orientação da bancada / votos nominais em que houve orientação | Câmara `/votacoes/{id}/orientacoes` | **Não.** Nova tabela `orientacoes_votacao` |
| 5 | Alinhamento ao governo | mesmo cálculo, usando a orientação "Governo" | mesma | **Não** (mesma tabela) |
| 6 | Produção legislativa | proposições de autoria por tipo (PL, PEC, REQ…) e quantas chegaram a votação/aprovação | Câmara `/proposicoes?idDeputadoAutor=`; Senado `/materia/autoria` | **Não** |
| 7 | Processos judiciais | lista por tribunal, grau e polo; só exibição, sem pontuação | DataJud (CNJ) | Sim (`processos_judiciais`) |
| 8 | Benefícios recebidos | auxílio-moradia / imóvel funcional, passaporte diplomático etc. | Câmara dados abertos (quando houver) + curadoria com link de fonte | Não. **Fase 2** |

Regras de cálculo:
- Fidelidade e alinhamento contam só votos `sim`/`não` em votações nominais com orientação `sim`/`não`.
  Abstenção, obstrução e ausência ficam fora do denominador e aparecem num contador separado
  ("Obstruiu 4 vezes, absteve-se 2").
- Orientação "Liberado" não entra.
- Percentil calculado entre os parlamentares da mesma Casa com dados suficientes no mesmo período.
- Processos não viram nota: DataJud não diz de forma confiável se houve condenação, e um processo como
  autor não é igual a um como réu. Mostrar polo e grau com texto claro.
- Senado: fidelidade e alinhamento ficam "Não disponível" até achar fonte de orientação de bancada.

## Compare seu voto

- Curadoria publica uma lista de **votações em destaque** (10–20 por legislatura) com resumo em linguagem
  simples, o que "Sim" e "Não" significavam e links para a íntegra.
- Critérios de seleção públicos, na página de metodologia: votação nominal, repercussão nacional, equilíbrio
  entre temas (economia, costumes, meio ambiente, segurança, gastos públicos) e entre propostas do governo e da
  oposição. Cada inclusão traz a data e o motivo.
- O cidadão marca Sim / Não / Pular em cada uma e vê, para qualquer parlamentar, "votou como você em 7 de 9".
- **Privacidade:** opinião política é dado pessoal sensível (LGPD, art. 5º, II). O cálculo roda no navegador e
  as respostas ficam em `localStorage`. Salvar na conta é opcional, com consentimento explícito e botão de apagar.

## Backend (mudanças)

- `orientacoes_votacao(id, votacao_id FK, sigla_bancada, orientacao)` + worker `sync_orientacoes`
  (chama `/votacoes/{id}/orientacoes` para cada votação nominal sincronizada).
- `teto_cota(uf, ano, valor_mensal)` com seed a partir do Ato da Mesa.
- `proposicoes_autoria(id, politico_id FK, id_externo, sigla_tipo, numero, ano, ementa, situacao)` + worker.
- `votacoes_destaque(votacao_id FK, tema, resumo, significado_sim, significado_nao, motivo_inclusao, incluida_em)`.
- `services/indicadores_service.py`: calcula os 7 indicadores por político e período e o percentil entre pares.
  Resultado em cache no Redis, recalculado depois de cada sync noturno.
- **Feito (2026-11-05):**
  - Tabelas `orientacoes_votacao` e `teto_cota` (migração `f1a2b3c4d5e6`).
  - Worker `sync_orientacoes`, que roda todo dia, mais `POST /sync/orientacoes`.
  - `services/indicadores_mandato_service.py`.
  - Rota `GET /politicos/{id}/indicadores-mandato`. O nome `/indicadores` já era usado pelos dados do IBGE.
  - Correção da ordenação de `ranking_presenca`.
  - Ainda faltam: Redis, `proposicoes_autoria` e `votacoes_destaque`.
- **Pendente:** preencher `teto_cota` com os valores do Ato da Mesa vigente. Até lá, o uso da cota volta
  como `indisponivel`.
- Limite conhecido: a fidelidade compara o voto com a orientação do partido **atual** do parlamentar.
  Quem trocou de partido no meio do período sai com o número distorcido.
- Rotas:
  - `GET /politicos/{id}/indicadores-mandato?periodo=ano:2026|mandato` → lista de indicadores com
    `{chave, valor, unidade, percentil, n_pares, detalhe_url, fonte_url, atualizado_em, status}`
    (`status`: `ok` | `insuficiente` | `indisponivel`).
  - `GET /votacoes/destaque` → votações curadas + voto de cada parlamentar (para o cálculo no cliente).
- Corrigir `ranking_presenca`: hoje ordena por número de presenças, não por percentual, então favorece quem
  tem mais sessões no período.

## Frontend — direção visual

**Feito (2026-11-05):**
- Componente `components/indicadores-mandato.tsx`, colocado no perfil entre o cabeçalho e as abas.
- Tokens `--ind-*` em `globals.css`.
- A API devolve `distribuicao` com os valores dos pares, que a régua usa para desenhar os pontos.
- Conferido com dados fictícios num SQLite local, em 375 px e no desktop, para deputado e senador.
- Ainda faltam:
  - Compare seu voto.
  - Teste de tema escuro (o site ainda não liga `.dark`).
  - Teste só com teclado.

### O que as críticas mostraram

**ranking.org.br (perfil Adriana Ventura, 2026; medido com getComputedStyle):**
- Vale copiar o padrão de informação:
  - A nota vem sempre com a posição e o tamanho do grupo ("1º da Câmara de 497").
  - Cada componente abre os dados brutos (disponível / gasto / economizado; 62 sessões, 61 presenças, faltas
    justificadas e não justificadas).
  - O período fica na URL (`?ano=2026`).
- Não vale copiar:
  - No celular, a explicação da nota só começa por volta de 2.360 px, depois da biografia.
  - Card com rolagem interna dentro da rolagem da página.
  - Rótulos de 8 px.
  - Contraste de 2,2:1 em "PONTOS" e nas abas inativas; 2,9:1 no verde de "economizados".
  - Alvos de toque de 16 a 26 px.
  - A barra de gastos usa só vermelho e verde.
  - Interrupções: banner de cookies sem opção de recusar e modal de doação no meio da leitura.
  - Componentes que somam 10,26 com total 10,00.
  - A estética (azul-noite, verde-limão, Poppins) é de template; a identidade vem só dos dados.

**Perfil atual da Clareza (avaliado pelo código; a produção no Railway está devolvendo 404):**
- Funciona:
  - O azul `#1e3a5f` sobre fundo quente.
  - `tabular-nums`.
  - A faixa de 3 métricas em `perfil-header.tsx:265`.
  - Abas roláveis no celular.
  - Skeletons.
- Problemas:
  - Kit de cards SaaS: `rounded-xl` + `card-hover` + ícone em círculo pastel.
  - O tema escuro está definido, mas nunca é aplicado.
  - Hex soltos: `circular-progress.tsx:14`, `raio-x-card.tsx:171-274`, `ring-purple-500` em `perfil-header.tsx:147`.
  - Contraste baixo: âmbar sobre branco 3,2:1; verde sobre verde-claro 3,3:1.
  - Cor como único sinal: anel de presença, ícone de ética.
  - Números sem referência: `GASTOS_REFERENCE = 50000` é inventado em `raio-x-card.tsx:166`.
  - "Ficha limpa" é juízo, não fato.
  - Presença e gastos são calculados em dois lugares.

### Trabalho principal da tela

Em 5 segundos no celular: **"este parlamentar está acima ou abaixo dos colegas em quê, e de onde vem isso?"**
Quem usa é o eleitor comum, de passagem, desconfiado de viés. A tela precisa parecer registro público, não
propaganda nem placar.

Vocabulário visual: a **régua de agrimensor** e a **lista de chamada**. O ponto do parlamentar no meio dos
pontos de todos os colegas. É isso que diferencia a tela, não efeito.

### Tokens do módulo (entram em `globals.css`, com versão `.dark` de verdade)

| Papel | Claro | Escuro | Nota |
|---|---|---|---|
| `--ind-fundo` | `#fafaf8` | `#12161d` | o fundo atual do site |
| `--ind-superficie` | `#ffffff` | `#1a202a` | |
| `--ind-tinta` | `#1a1f2b` | `#e6e8ec` | |
| `--ind-tinta-suave` | `#555c69` | `#a3abb8` | ≥ 6:1 nos dois temas; mínimo para rótulos e unidades |
| `--ind-parlamentar` | `#1e3a5f` | `#8fb3e0` | o ponto/barra "dele"; mesmo azul da marca |
| `--ind-pares` | `#c3cad4` | `#3b4453` | pontos dos colegas (só decoração de contexto; ≥ 3:1 não exigido) |
| `--ind-mediana` | `#1a1f2b` | `#e6e8ec` | traço vertical |
| `--ind-concorda` | `#1e3a5f` | `#8fb3e0` | Compare seu voto, sempre com ● + "Votou como você" |
| `--ind-diverge` | `#9a3d0c` | `#f0a36b` | sempre com ○ + "Votou diferente"; 6,9:1 sobre branco |

Decisão de neutralidade: **nenhum verde/vermelho de "bom/ruim" nos indicadores.** Estar acima ou abaixo
da mediana é posição, não mérito: gastar menos da cota nem sempre é melhor, e alinhar-se ao governo não é
virtude nem defeito. O único par de cores com sentido é concorda/diverge, e quem define esse sentido é o
próprio usuário.

Tipo: Inter (já carregada; trocar de fonte só no módulo destoaria), `tabular-nums` em todo número.
Escala 1,25: 14 / 16 / 20 / 25 / 31 px. Nada abaixo de 14 px. Pesos: 400 texto, 600 rótulo do indicador,
700 só no valor.

Espaço: 4 / 8 / 12 / 16 / 24 / 32. Raio: 8 px no bloco do módulo, 4 px em controles, 999 px só no ponto
da régua. **Sem sombra e sem `card-hover`.** Indicadores são linhas separadas por filete, não cards.

Movimento: 150 ms ease-out apenas para abrir o detalhe. Sem count-up. O único momento animado é o ponto
do parlamentar deslizando até a posição quando o usuário troca o período. Respeitar `prefers-reduced-motion`.

### Layout

```
Opção A — linhas com régua (escolhida)    Opção B — grade de cards 2×N
┌──────────────────────────────────┐     ┌───────────┐┌───────────┐
│ Período [2026|2025|Mandato]      │     │ Presença  ││ Cota      │
│──────────────────────────────────│     │ 98%       ││ 10%       │
│ Presença em plenário        98%  │     └───────────┘└───────────┘
│ ·· ···:::::|::::::●· ··          │     ┌───────────┐┌───────────┐
│ 61 de 62 sessões · mediana 91%   │     │ Fidelid.  ││ Governo   │
│ Mais presente que 82% da Câmara ▸│     └───────────┘└───────────┘
│──────────────────────────────────│
│ Uso da cota parlamentar     10%  │
│ ...                              │
└──────────────────────────────────┘
```

A tem uma coluna, alinhada à esquerda, e lê igual em 375 px e no desktop. B repete o kit de cards e não
tem espaço para a régua nem para a frase de comparação. **Fica a A.**

Ordem no perfil: nome e cargo → seletor de período → indicadores → Compare seu voto → abas atuais
(biografia, gastos detalhados etc.). A explicação aparece antes da biografia, o oposto do ranking.org.br.

Cada linha tem:
1. Nome do indicador e valor.
2. Régua: um ponto por colega da mesma Casa, traço da mediana e o ponto do parlamentar maior e em
   `--ind-parlamentar`. `role="img"` com descrição: "98%. Mediana da Câmara: 91%. 412 de 503 deputados
   abaixo."
3. Número bruto e mediana em texto.
4. Frase de comparação, que funciona sem cor.
5. `<button aria-expanded>` "Ver de onde vem" abre: registros (sessões, notas, votos), fonte com link e
   "Atualizado em dd/mm/aaaa". Sem rolagem interna; o detalhe empurra o conteúdo.

Estados:
- `insuficiente`: "Poucas sessões registradas em 2026. Escolha 'Mandato' para ver o período todo."
- `indisponivel`: "O Senado não publica a orientação das bancadas, então não dá para calcular." Linha em
  `--ind-tinta-suave`, sem régua.

**O único lugar ousado é a régua com os colegas.** Todo o resto do módulo fica quieto.

### Compare seu voto

- Botões segmentados "Sim / Não / Pular", com ≥ 44 px, texto e ícone. Um cartão de votação por vez no
  celular, com o resumo em linguagem simples e o que cada voto significava.
- Resultado: "Votou como você em 7 de 9". Lista das divergências com ● / ○ e texto.
- Aviso fixo, curto: "Suas respostas ficam só neste aparelho."

### Textos

- "Mais presente que 82% dos deputados", nunca "ótima presença".
- "Nenhum processo encontrado no DataJud", no lugar de "Ficha limpa".
- "Como calculamos" ligado à página de metodologia, em cada indicador.

### Piso de acessibilidade (critério de aceite)

- Contraste de texto ≥ 4,5:1 nos dois temas, inclusive rótulos e unidades.
- Alvos ≥ 44×44.
- Seletor de período e detalhes operáveis por teclado, com foco visível.
- Régua com descrição textual.
- Nenhum estado só por cor.
- 375 px sem rolagem horizontal.
- Zoom de 200%.

### Fora deste módulo (dívida achada na crítica, vale um PR próprio)

- Ativar o tema escuro (hoje `.dark` nunca é aplicado).
- Migrar hex soltos para tokens.
- Escurecer âmbar e verde das pílulas para ≥ 4,5:1.
- Unificar o cálculo de `perfil-header` e `raio-x-card`.
- `ranking-table` com `aria-sort` e botões de ordenação.
- Investigar o 404 da produção no Railway.
