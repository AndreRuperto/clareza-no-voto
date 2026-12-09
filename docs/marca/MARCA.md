# Marca · Clareza no Voto

**Conceito:** um ✓ sobre uma faixa de marca-texto, numa placa azul-tinta. É o gesto de quem confere um documento.
Prancha: "Clareza no Voto · Design" (https://claude.ai/artifact/B2duvhFFMxf54K8eRzyHhS) e "Logos e Favicons"
(https://claude.ai/artifact/6sB17goMpZLvutNtCgKRi7).

| Arquivo | Uso |
|---|---|
| `simbolo.svg` | 48 px para cima: ícone da Apple (`apple-icon.tsx`), cabeçalho (`components/marca.tsx`), og-image |
| `simbolo-pequeno.svg` | 16–32 px: favicon (`src/app/icon.svg` e `favicon.ico`) |
| `simbolo-mono.svg` | uma cor (`currentColor`), com o ✓ e a faixa vazados |
| `exportados/folha-de-teste.png` | teste renderizado (abas clara e escura, borrão, maskable) e `relatorio.json` |

## Cores
Placa `#14213D` · faixa `#FFD84D` · ✓ `#FFFFFF`. Na versão pequena, contorno `#8FA3C8`: 4,7:1 sobre a aba escura
e 7,1:1 sobre o fundo escuro do app.

## Por que a versão pequena é outro desenho (09/12/2026)
Auditoria com a skill `logo`:
- A 16 px, o ✓ branco sobre a faixa amarela se fundia num borrão, porque branco sobre amarelo dá 1,4:1.
- Na aba escura, a placa azul-tinta sumia: só 15% do símbolo tinha 3:1.

A versão pequena resolve as duas coisas:
- a faixa passa para baixo do ✓, como um sublinhado;
- o ✓ fica mais grosso (traço 8 em 64);
- a placa ganha um contorno claro.

Na versão grande nada mudou.

Pendências:
- **Símbolo grande sobre fundo escuro.** Sobre `#0F1626` a placa some (o `relatorio.json` acusa erro). No site isso
  não aparece: no escuro, o cabeçalho usa a versão invertida, com placa branca. Se a marca grande for usada sobre
  fundo escuro (post, app instalado), usar a placa branca ou o contorno da versão pequena.
- **Busca de anterioridade (WIPO/INPI):** ainda não foi feita.

## Histórico
- 09/12/2026: versão pequena e versão em uma cor, pedidas pelo André junto com a revisão do contraste
  amarelo/branco/azul. O desenho grande continua o original.
