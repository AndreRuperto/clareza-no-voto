# ADR 012: Emendas coletadas pelo PC, não pelo servidor

| | |
|---|---|
| **Status** | Aceita |
| **Data** | 2026-12-29 |
| **Onde** | `scripts/coletar_emendas.py`, `backend/app/workers/importar_emendas.py` |

## Contexto

O TransfereGov responde 403 (Cloudflare) ao servidor do Railway e 200 ao PC do André (visto em 29/12/2026; não se sabe
desde quando). A rotina diária terminava como sucesso com zero emendas, e 385 de autores do cadastro faltavam no banco.

## Decisão

- Uma tarefa agendada no PC baixa as emendas do ano anterior e do corrente, uma vez por semana.
- Os dados vão pela entrada padrão do `railway ssh` para o Celery Worker, que não hiberna ([ADR 010](010-site-e-api-hibernam-sem-acesso.md)).
- Quem escolhe o dono, confere e grava é o servidor, numa transação. Sem `--gravar`, só simula.
- Travas: recusa pacote cortado, ano com menos de 90% do que já está gravado e mais de 20 mudanças de dono.
- A execução aparece no painel, e a rotina diária avisa se passarem 21 dias sem coleta.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Proxy ou outro endereço para o servidor | Contorna um bloqueio da fonte e custa por mês. |
| Senha do banco no PC | Mais um segredo com acesso total, num arquivo local. |
| Rota na API com token | Mais uma porta aberta na internet para um envio por semana. |

## Consequências

- Depende do PC ligado e do `railway` conectado à conta. Emenda atrasada alguns dias pesa pouco.
- Emenda já gravada não é atualizada: situação e valor ficam como na primeira coleta, como já era.

## Revisitar quando

O TransfereGov voltar a aceitar o servidor, ou o PC deixar de ficar ligado toda semana.
