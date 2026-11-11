# Auditoria da produção — 11/11/2026

## Escopo e evidência

Projeto Railway `3cda1f39-9519-48b9-8d54-3f86964adb41`, ambiente production.
Nenhuma credencial, token ou dado individual de doador/fornecedor foi incluído neste relatório.

- Migração atual: `a7c1e2d3f4b5`, confirmada em `alembic_version` por conexão privada com TLS.
- Senha do login PostgreSQL existente rotacionada; conexão nova aceita e senha antiga rejeitada. Nenhum proprietário, privilégio ou registro foi alterado nessa operação. Deploy `ec84d935-99b1-4c6a-8a43-64f494149485`.
- Chave de assinatura da API substituída; backend, Worker e Beat implantados com referências atualizadas. Sessões anteriores precisam de novo login.
- Consulta pública `/dados/resumo` após a rotação: 66.353 políticos, 104.307 gastos, 648 deputados e 81 senadores. O número de deputados ainda reflete o bug corrigido neste PR; não representa 648 cadeiras.
- Redis → Celery Worker → importação simulada de 2022, RR, limite 1 → auditoria PostgreSQL: sucesso, 1 registro, nenhuma gravação de político. Task `ops-dryrun-a6d6feba-42bf-4448-9a8d-521126aac55f`, execução 9, concluída `2026-11-11T03:09:03Z`. Deploy da verificação `f9229026-2e11-4aa7-8a4f-0b253e7243e2`.
- Worker e Beat: uma réplica cada; sem falhas pendentes após a atualização. O Beat já teve envios horários consumidos pelo Worker; não se antecipou a rotina de produção para testar o agendamento.

## Interface publicada

PR #16 já incorporado em main e publicado. Quatro cenários determinísticos passaram no bundle publicado: desktop/móvel, claro/escuro, teclado, rolagem, bandeiras locais, seleção e limpeza do município.

Teste complementar com APIs reais, viewport 375 × 812: RJ mostrou 1.214 vereadores; município São José do Vale do Rio Preto selecionado; popup com 306px; sem transbordamento horizontal ou erro JavaScript. `/admin/dados` redirecionou visitante ao login; `/admin/dados/cobertura` devolveu 403 sem autenticação. A sessão administrativa no navegador não foi testada; os casos autorizado e não autorizado passam nos testes da API.

## Qualidade do banco antes das correções desta rodada

| Verificação | Resultado |
| --- | ---: |
| Perfis | 66.353 |
| Grupos com mesmo nome normalizado, cargo, UF e município | 0 |
| Duplicatas de financiamento por político/ano | 0 |
| Cargo ativo com fim de mandato vencido | 0 |
| Sem início/fim de mandato | 938 / 938 |
| Sem URL de foto | 1.086 |
| Financiamentos | 47.456 |
| Receitas e despesas zero com bens positivos | 46.494 |

Ausência de duplicatas por esse critério não exclui duplicatas com nomes diferentes. URL preenchida não prova imagem acessível. Resultado eleitoral não confirma permanência no cargo após afastamento, cassação ou suplência.

Fotos ausentes: 27 governadores, 1.035 deputados estaduais e 24 distritais. Foram conferidos os IDs dos 27 governadores contra o CSV oficial de 2022 e tentadas as URLs correspondentes do TSE; todas retornaram HTTP 403 neste ambiente. Nenhuma URL não verificada foi gravada. Fotografias de 2022 e confirmação dos mandatos estaduais/municipais continuam pendentes de fonte acessível e validação.

## Correção do exercício federal

A consulta por legislatura reúne quem passou pelo período, incluindo suplentes e licenciados. A sincronização agora passa `dataInicio` e `dataFim` iguais à data corrente. A fonte oficial retornou **513 IDs distintos** em 11/11/2026. Antes de qualquer escrita, o importador exige 513 IDs distintos; uma lista vazia, incompleta, duplicada ou sem o filtro diário aborta a operação.

Os ausentes no rol diário deixam de ser marcados como deputado atual; seus históricos continuam preservados e nenhuma data exata de afastamento é inventada. O rol completo da legislatura atual continua sendo importado apenas para inserir históricos ainda ausentes. A trava conservadora também abortará em caso de uma vaga legítima: exige conferência da fonte antes de relaxar a regra.

Na primeira prévia de produção após o PR #18, a API recebeu `idLegislatura` junto com as datas e devolveu 882 linhas / 648 pessoas. A trava abortou antes de abrir a transação; nenhum político foi alterado por essa tentativa. A verificação com a mesma função corrigida confirmou que remover `idLegislatura` quando há data retorna 513 linhas / 513 pessoas. Consultas históricas continuam passando `idLegislatura` sem datas. A regressão desses parâmetros está coberta nos testes; o resultado real foi verificado diretamente na API oficial.

## Reconciliação financeira limitada

Plano: [2026-11-11-finance-rr-plan.json](2026-11-11-finance-rr-plan.json). Cinco vereadores de RR, eleição ordinária de 2024, somente registros existentes com ambos os totais zerados. Foram baixados 4.808.151 bytes por HTTP Range, sem baixar o ZIP nacional inteiro; hashes dos dois CSVs, ETag e valores anteriores estão no plano. Receitas diretas e despesas contratadas foram lidas separadamente, com Decimal, sem misturar arquivo BRASIL, doador originário ou despesas pagas.

A prévia encontrou identificadores repetidos com linhas diferentes. Até esclarecer a granularidade dessas linhas, os candidatos afetados foram excluídos integralmente deste lote. Ausência de transação não foi convertida em zero. Não se extrapolou a validação deste lote para o país.

A aplicação confere ID TSE, político, UF, cargo, ano, ID financeiro e valores anteriores sob trava; qualquer divergência rejeita as cinco alterações. Uma transação única grava os totais e o histórico com hash do plano; repetição do mesmo lote é ignorada. O arquivo mantém os valores anteriores para reversão com conferência dos valores atuais.

Aplicação concluída em `2026-11-11T03:25:27Z`, deploy `245e3ce9-d1a8-4c94-9b86-449090bfe59a`: cinco registros atualizados e releitura direta do banco aprovada. Hash do plano aplicado: `140c581ddc12517a1f59ee439647ce00408cc83daf069173931e41a561d81d62`.

O script exato da transação também passou, antes da produção, em PostgreSQL 16 local: uma divergência no último registro não gravou nenhuma das outras alterações; o lote completo gravou cinco alterações e uma auditoria; uma segunda execução não gravou novamente. O banco local foi encerrado após o teste.

## Validação e pendências

- Suíte local do backend: 156 testes aprovados. Revisão independente: nenhum achado bloqueante; os casos adicionais sugeridos foram incluídos.
- GitHub Actions: jobs não iniciam porque o orçamento da conta impede novo uso. O usuário decidiu **manter o limite e deixar Actions pendente**. Nenhuma configuração de cobrança foi alterada; testes locais não equivalem a CI verde.
- Reconciliação nacional, interpretação dos identificadores repetidos, imagens de 2022, 938 pares de datas ausentes e confirmação de exercício nas fontes estaduais/municipais permanecem pendentes. Nenhum perfil foi excluído ou fundido automaticamente.

Links: [Railway](https://railway.com/project/3cda1f39-9519-48b9-8d54-3f86964adb41), [site](https://clareza-no-voto.up.railway.app/vereadores), [painel](https://clareza-no-voto.up.railway.app/admin/dados), [PR dos seletores](https://github.com/AndreRuperto/clareza-no-voto/pull/16).
