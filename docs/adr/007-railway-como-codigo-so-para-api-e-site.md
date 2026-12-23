# ADR 007: Railway como código só para a API e o site

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-23 |
| **Onde** | `.railway/railway.ts`, no lugar de `backend/railway.toml`, `frontend/railway.toml` e `backend/railway-worker.toml` |

## Contexto

O Railway deixa de ler `railway.toml` em 01/01/2027. O Backend e o Frontend dependem desses arquivos para o
Dockerfile, a checagem de saúde (`/health` e `/`) e o limite de 3 reinícios: nada disso está gravado nos
serviços. O Celery Worker não lê arquivo nenhum; a configuração dele já está no painel, e o
`railway-worker.toml` não tinha efeito.

O conversor do Railway (`railway config migrate`) gera um arquivo com o projeto inteiro e aplica o
`backend/railway.toml` a todo serviço da pasta `/backend`. Com isso, o Celery Worker ganharia a checagem
`/health`, que ele não atende, e o deploy dele passaria a falhar.

## Decisão

- `.railway/railway.ts` declara só o Backend e o Frontend, com os mesmos valores dos arquivos antigos.
- O arquivo tem nome de dono (`partial = "clareza-no-voto-web"`): o Railway só mexe no que ele declara.
- Variáveis ficam fora (`managed: false`): segredos só no painel.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Usar o arquivo gerado pelo conversor | Põe a checagem de saúde da API no Celery Worker. |
| Declarar o projeto inteiro | Um erro no arquivo passaria a alcançar o Postgres e o Redis, sem ganho hoje. |
| Gravar tudo no painel e ficar sem arquivo | A configuração sairia do histórico do Git e da revisão por PR. |

## Consequências

- O arquivo não muda a produção sozinho: mudança de configuração pede `railway config plan` e
  `railway config apply`, que publica os serviços alterados.
- Esta troca tem ordem: aplicar **antes** do merge. Se os arquivos antigos saírem primeiro, o deploy do merge
  roda sem checagem de saúde e sem o limite de 3 reinícios.
- A configuração do Celery Worker, do Postgres e do Redis continua só no painel.

## Revisitar quando

A configuração do Celery Worker precisar mudar com frequência, ou o projeto ganhar um segundo ambiente.
