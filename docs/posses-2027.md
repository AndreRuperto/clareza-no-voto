# Posses de janeiro de 2027 — checklist

Auditoria de 31/12/2026. Posses: presidente em 05/01/2027, governadores em 06/01/2027.

## Estado atual (main)

- Presidente não é cargo do sistema (`cargo_atual` não tem `presidente`): a posse de 05/01
  não muda ficha nenhuma. Criar ficha do presidente é funcionalidade nova.
- Governadores e deputados estaduais/distritais vêm de `sync_eleitos_tse` com o TSE de 2022
  (mandato 2023-01-01 a 2026-12-31). Nenhum job agendado importa eleitos do TSE; a rotina
  diária só atualiza cadastro de Câmara e Senado.
- `sync_eleitos_tse` rejeita `ano=2026` ("Use 2022 ou 2024") — de propósito, até a posse.

## Antes de importar 2026 (não chutar)

1. Ler os códigos `CD_ELEICAO` das eleições ordinárias de 2026 (1º e 2º turno) do arquivo
   real `consulta_cand_2026.zip` (Portal de Dados Abertos do TSE). Os de 2022 são 546/547 e
   os de 2024 são 619/620; código errado importa suplementar como ordinária ou não importa nada.
2. Decidir o destino de quem sai: não existe `ex-governador`/`ex-deputado-estadual` no
   Literal `Cargo` da API nem no frontend. Sem isso, o importador cria a linha nova (SQ muda
   a cada eleição) e a antiga continua ativa — dois governadores por UF.
3. Decidir a identidade da ficha: SQ novo para a mesma pessoa (reeleito) cria ficha duplicada
   se o upsert continuar só por `id_externo_tse`. E, para SQ já existente, o update atual não
   sobrescreve `cargo_atual` nem datas de mandato.
4. Definir as datas do mandato 2027–2030 a partir da posse (06/01/2027), não copiar o padrão
   01/01–31/12 de 2022 sem conferir.
5. Só rodar a importação depois da posse. Resultado eleitoral do TSE não confirma permanência
   no cargo; fonte atrasada ou divergente é pendência reportada, nunca posse confirmada.

## O que este PR faz

- `conferir_frescor` (passo final da rotina diária) passa a acusar mandato vencido de cargo
  ativo, por cargo. Cobre a posse de 06/01: se a importação não rodar, a rotina marca o
  problema todo dia em vez de a ficha vencer em silêncio. Não muda nenhuma ficha.
- Teste guarda que 2026 ainda não é importável antes da posse e das decisões acima.

## Verificação nos dias 5 e 6

- 05/01: confirmar que nada quebrou e registrar que presidente segue fora do escopo, salvo
  decisão nova.
- 06/01: conferir as 27 fichas de governador (e deputados estaduais) contra o TSE; reportar
  o que atualizou, o que ficou pendente e qualquer fonte oficial atrasada, pelo nome.
