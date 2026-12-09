# Marca · Clareza no Voto

**Conceito: colchetes de revisão.** Os colchetes `[ ]` que o revisor usa para marcar o trecho que importa, com o
trecho grifado dentro. É o gesto do produto: conferir o que o parlamentar fez e marcar o que merece atenção.
Prancha: "Clareza no Voto · Design" (https://claude.ai/artifact/B2duvhFFMxf54K8eRzyHhS).

| Arquivo | Uso |
|---|---|
| `simbolo.svg` | 48 px para cima: placa tinta, colchetes papel, grifo amarelo com a linha de texto em tinta. Ícone da Apple (`apple-icon.tsx`) e og-image |
| `simbolo-pequeno.svg` | 16–32 px: favicon (`src/app/icon.svg` e `favicon.ico`); traço mais grosso e grifo sem linha |
| `simbolo-mono.svg` | uma cor (`currentColor`), sem placa, linha vazada |
| `components/marca.tsx` | cabeçalho e rodapé: sem placa; colchetes e linha em `currentColor`, grifo em `--marca-texto` |
| `exportados/folha-de-teste.png` | teste renderizado (abas clara e escura, telas 1×/2×/3×, borrão, maskable) e `relatorio.json` |

## Cores
Tinta `#14213D` · papel `#F6F5F1` · marca-texto `#FFD84D`; no tema escuro, sem placa, o grifo usa o âmbar `#846612`
(texto claro sobre ele 4,7:1). Regra: nada claro sobre o amarelo; a linha sobre o grifo é tinta (11,5:1).

## Construção (grade 64)
- Colchetes: haste 7 (8 na versão pequena), braços de 7–8 de altura, y 10–54 na placa.
- Grifo: 26×14 girado −4° (24×12 reto na versão pequena, mais largo que alto para não ler como "parar").
- Linha: 18×3 sobre o grifo, só de 48 px para cima.

## Teste (09/12/2026, `exportar.py`)
- A 16 px, os colchetes e o grifo aparecem nas abas clara e escura.
- Na aba escura a placa some (31% do símbolo com 3:1), mas os colchetes claros sozinhos continuam sendo o símbolo.
- Borrão e zona segura do maskable: ok.

## Histórico
- **09/12/2026: logo refeita do zero, a pedido do André.**
  - Desenhei 12 sementes em preto e cortei 9:
    - clichês: urna, lupa e o ✓, que parece ícone de lista de tarefas;
    - risco de parecer oficial: as cúpulas do Congresso;
    - ícones genéricos: documento dobrado e linhas de texto;
    - confusas a 16 px: a seta e a página com régua.
  - Três conceitos foram para o teste: recibo, colchetes e C com grifo.
  - A escolha foi da pessoa "frontend sênior" da banca, numa consulta sem rodada formal: colchetes (8 de 10 em leitura a 16 px e no borrão).
  - O recibo saiu porque lembra o voto impresso, pauta partidária. O C saiu porque a 16 px vira "G" ou plugue.
  - Ajustes pedidos e aplicados: grifo mais largo que alto, braços mais curtos, linha mais grossa.
- **Antes:** ✓ sobre faixa de marca-texto numa placa tinta.
- **Busca de anterioridade (WIPO/INPI):** ainda não foi feita.
