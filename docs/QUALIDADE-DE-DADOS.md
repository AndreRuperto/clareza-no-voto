# Qualidade de dados

Dois erros achados nos gastos da Câmara, como foram corrigidos e medidos, e as checagens que rodam depois de cada coleta.
Resumo no [README](../README.md).

## O caso do sinal trocado

Em 2026, **469 dos 638 parlamentares apareciam com gasto total negativo** no ano. A causa estava
na fonte: a API da Câmara publica `valorLiquido` com o sinal trocado em boa parte das despesas (uma nota de
R$ 589 sem glosa sai como `-589`).

A correção (`backend/app/workers/sync_gastos.py`, função `valor_gasto`):

- o valor passa a ser `valorDocumento - valorGlosa`, e o sinal vem do documento;
- o documento só é negativo de verdade em compensação de bilhete aéreo, e esse caso continua negativo;
- um job de correção regrava no lugar os lançamentos antigos e apaga as cópias negativas que não existem na Câmara;
- os casos estão nos testes de `backend/tests/test_gastos_sinal.py`, incluindo o caso real da API.

Medição em produção em 01/12/2026, depois do job de correção: numa amostra fixa de 40 deputados, 2024 e 2025 completos para
39 e 38 (antes, 25 e 4). Dos 160 totais anuais da amostra, 1 ainda saía negativo: Carlos Gomes, 2024, −R$ 2.826 contra
R$ 6,40 na Câmara ([método, JSON bruto e o caso](measurements/README.md)). A causa era outra, descrita abaixo.

## Lançamentos iguais que viravam um

A deduplicação dos gastos usava a chave `(data, valor, CNPJ)` ([ADR 001](adr/001-chave-natural-para-deduplicar-gastos.md)),
porque a importação não guardava um identificador. O Carlos Gomes tinha três passagens de R$ 1.469,95 no mesmo dia, e
a chave juntava as três. Numa amostra de 9 deputados em 2024, essa chave juntava 191 de 2.608 lançamentos reais (7%).

A API da Câmara manda `codDocumento`, `codLote`, `parcela` e `numDocumento`. Eles sozinhos também não bastam: a
compensação de uma passagem sai com o mesmo código do bilhete, e há lançamentos idênticos em tudo. A chave nova
([ADR 005](adr/005-gastos-identificados-pelo-lancamento-da-camara.md)) é o hash do que a Câmara publica mais o número
da ocorrência, com restrição única no banco; o reprocesso atualiza no lugar, numa transação por deputado e ano, sem
a ficha zerar no meio. Se a Câmara devolver uma resposta vazia, ou sem mais de 20% do ano já gravado, nada é apagado
e o job termina pedindo revisão. Os casos reais estão em `backend/tests/test_gastos_lancamento.py`.

O reprocesso de 2023 a 2026 rodou em produção em 06/12/2026 (104 de 104 lotes, sem erro) e pegou mais dois problemas: a
Câmara passou a mandar `codDocumento` como UUID em 2025, maior que a coluna, e linhas antigas com CNPJ vazio não eram
reconhecidas e ficavam ao lado das novas (2.592 duplicatas, R$ 2,7 milhões). Depois das correções, nenhuma linha da
Câmara desde 2023 ficou sem o identificador novo. Na amostra fixa de 40 deputados, 2024 e 2026 completos para os 40,
**nenhum total anual negativo** e o Carlos Gomes em 2024 com R$ 6,40, igual à Câmara
([medição](measurements/README.md)).

## Testes de dados que falham a rotina

O job não termina como "sucesso" se o que ficou gravado não fecha com a fonte. As checagens rodam depois de gravar,
e a falha aparece no painel `/admin/sincronizacao` como "REVISAR ...", com a execução marcada como parcial:

- **Total anual negativo** de um deputado (só a compensação de uma passagem, sem o bilhete, por exemplo).
- **Contagem gravada diferente da resposta da Câmara** para o deputado e o ano (`DadosInconsistentes`).
- **Resposta vazia ou queda de mais de 20%** do ano: nada é apagado (`QuedaSuspeita`).
- **Frescor**, último passo da rotina diária: gasto da Câmara mais novo com mais de 45 dias, ou votação e presença
  com mais de 60, viram erro ("Conferir se os dados de hoje chegaram"). Os limites cobrem o atraso da Câmara para
  lançar despesas e o recesso.
