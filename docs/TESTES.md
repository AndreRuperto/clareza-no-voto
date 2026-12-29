# Testes e CI

Como os testes são montados e o que o CI exige. Os comandos e a contagem estão no [README](../README.md#testes).

Dois testes do back-end precisam de um Redis (`TEST_REDIS_URL=redis://...`); sem ele, aparecem como pulados. No CI
eles rodam, e com o Redis ligado os testes de login também usam o limite guardado no Redis.

O frontend tem testes com Vitest e Testing Library (`src/**/*.test.ts(x)`: busca por estado, cargos, votações, tokens,
mensagens de erro e renovação do token na API, formulário de login e cadastro, as abas da ficha separando falha de consulta de resposta vazia, e o papel da parte nos processos) e um smoke com Playwright
(`e2e/busca.spec.ts`), que roda a busca no build de produção, no desktop e num celular, com a API simulada por
`page.route`. Por isso não precisa do back-end.

Os testes do backend usam SQLite assíncrono em memória, e as APIs externas são simuladas. Para rodar os mesmos testes
num Postgres, aponte `TEST_DATABASE_URL=postgresql+asyncpg://...` para um banco vazio. O CI
(`.github/workflows/validate-data.yml`) roda a cada PR e push na `main`: o lint (ruff e ESLint), os testes no SQLite
(com um Redis de serviço), os testes, o build e o smoke do frontend e, num
PostgreSQL 16 de verdade, as migrações (sobe todas num banco vazio, confere com `alembic check` que batem com os modelos,
desce tudo até a base, sobe de novo e roda o seed com conferência) e a suíte inteira de novo. A `main` é protegida por um
ruleset do GitHub: só entra o que passou nos jobs `backend`, `migracoes` e `frontend`, com a branch atualizada em
relação à `main`, sem exceção para administradores; force push e exclusão da `main` também são bloqueados.

A API da ficha (`/politicos/{id}/...`) devolve 404 para id que não existe e 422 para parâmetro que a rota não conhece,
em todas as rotas, por uma dependência comum (há teste que quebra se uma rota nova ficar sem ela). Sem token, as rotas
autenticadas respondem 401. O login bloqueia depois de 5 senhas erradas para o mesmo e-mail ou 20 falhas do mesmo IP
em 15 minutos; o contador fica no Redis da fila do Celery, então vale para todas as réplicas e sobrevive a reinício. Se
o Redis não responder, o limite volta para a memória do processo até ele voltar (`backend/app/core/limite_login.py`).
