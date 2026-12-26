# ADR 008: registro de ética de carga em massa aparece rotulado como "não conferido", não é ocultado

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-26 |
| **Onde** | `backend/app/schemas/etica.py`, `frontend/src/components/tab-etica.tsx`, `frontend/src/components/perfil-header.tsx`, `frontend/src/components/ui/estado.tsx` |

## Contexto

Parte dos registros de ética entrou por um script de carga (`backend/scripts/bulk_etica.py`, que grava
`verificado_por = "curadoria_em_massa"`), com fontes de imprensa e sem conferência registro a registro.
A banca de 26/12/2026 leu a API pública e encontrou 20 registros assim entre os 31 dos políticos de id 1 a 40,
publicados com a mesma aparência dos que vêm da Câmara ou foram conferidos à mão.

A conferência de 20/12/2026 mostrou que o risco é real: dos dez registros de tipo "condenação criminal",
oito precisaram de correção (ações cíveis classificadas como criminais, uma absolvição que não constava).
São afirmações sobre pessoas reais, e o README promete dados oficiais.

## Decisão

A API devolve em cada registro o campo calculado `conferido`, falso quando `verificado_por` é
`curadoria_em_massa`. Não há coluna nova nem migration: o rótulo sai da origem já gravada.

Na aba de ética, o registro não conferido leva o estado "Não conferido" (borda tracejada em grafite, ícone e
palavra) e a frase que pede para abrir a fonte. No topo da ficha, esses registros continuam contando, com um
selo ao lado dizendo quantos não foram conferidos.

Quem confere um registro pelo `/admin` grava o próprio nome em `verificado_por`, e o rótulo some sozinho.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Ocultar os registros até a conferência | Dois dos dez conferidos estavam certos: ocultar esconderia também fato verdadeiro e documentado, e a ficha passaria a dizer "nenhum registro" de quem tem condenação. Trocaria um erro por outro, menos visível. |
| Deixar como está e conferir aos poucos | O leitor não tem como saber qual registro foi conferido. |
| Coluna booleana `conferido` no banco | Duplicaria o que `verificado_por` já diz e pediria migration e carga em produção. |
| Apagar a carga em massa | Perde as fontes já reunidas, que são o ponto de partida da conferência. |

## Consequências

- Todo cliente da API (site, servidor MCP, quem consumir o JSON) recebe o rótulo sem mudar nada.
- A lista de origens não conferidas (`ORIGENS_NAO_CONFERIDAS`) é o único lugar a mexer se outra carga em lote for criada.
- O campo `verificado_por` continua público. Trocar por um valor menos cru fica para outra decisão.
- A prancha ganha o estado "Não conferido"; falta acrescentá-lo ao board "Estados do domínio".

## Revisitar quando

Todos os registros de `curadoria_em_massa` tiverem sido conferidos (o rótulo deixa de aparecer e o código pode
sair), ou se a conferência mostrar erro na maioria deles: aí ocultar passa a ser a opção mais honesta.
