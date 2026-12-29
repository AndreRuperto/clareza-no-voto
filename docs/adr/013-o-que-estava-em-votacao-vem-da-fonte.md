# ADR 013: O que estava em votação vem da fonte, com explicação fixa por tipo

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-29 |
| **Onde** | `backend/app/services/o_que_foi_votado.py`, `backend/app/workers/sync_votacoes.py`, `frontend/src/components/o-que-foi-votado.tsx` |

## Contexto

A ficha mostrava a ementa do projeto em toda votação. Um requerimento de urgência ou de retirada de pauta parecia o
voto no próprio projeto.

A Câmara tem o campo `proposicaoObjeto`, mas ele veio vazio em tudo que foi conferido. O que ajuda é
`descUltimaAberturaVotacao`, com dois limites medidos em 29/12/2026, em 77 votações nominais de 2023 a 2026:

- 32 vieram sem esse texto;
- em algumas, o texto é de **outra** votação: a API devolve a última abertura, que pode ser "Destaque 4" ao lado do
  resultado "Rejeitado o Requerimento".

No Senado, a descrição da votação já diz o que foi votado.

## Decisão

- `votacoes.texto_abertura` guarda o texto da Câmara sem tratamento. `NULL` é "ainda não buscado" e vazio é "a fonte não
  informou". A tela diz coisas diferentes nos dois casos.
- O texto só aparece quando combina com o resultado registrado. Se não combina, vale o registro oficial ("Aprovado o
  Requerimento de Urgência"). Se o registro também é vago, a tela diz que a fonte não informa.
- A explicação em linguagem simples é uma frase fixa por tipo de votação. Ela explica o termo, nunca o conteúdo do
  projeto, e não diz se votar Sim ou Não é bom.
- O link é montado só com códigos da fonte: a ficha da proposição na Câmara, a matéria no Senado ou, sem o código dela, a
  página da sessão.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Resumo escrito por IA | Pode errar ou tomar lado, e ninguém confere milhares de votações. |
| Mostrar sempre o texto de abertura | Em parte dos casos ele é de outra votação. |
| Escolher um item de `objetosPossiveis` | A lista traz todos os candidatos: escolher um seria deduzir. |

## Consequências

- A regra fica na leitura, então pode mudar sem nova carga.
- Votações da Câmara gravadas antes disto ficam sem o texto até a rotina passar por elas de novo. A diária cobre os últimos
  dias; o resto pede o job "Câmara: votações e presença" com período maior.
- Tipo de votação sem regra fica sem explicação, com o texto da fonte e o link.

## Revisitar quando

A Câmara preencher `proposicaoObjeto`, ou publicar um endereço por votação.
