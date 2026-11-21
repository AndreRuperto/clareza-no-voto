# MCP do Clareza no Voto — Claude Code e Codex

Servidor MCP local (stdio) que disponibiliza as consultas da API FastAPI do Clareza no Voto aos dois agentes. Não duplica dados, não acessa PostgreSQL diretamente e não necessita deploy no Railway.

## Instalação no Windows (PowerShell)

Na pasta raiz do repositório, com Python 3.11 ou superior:

~~~powershell
cd C:\Projetos\clareza-no-voto
python -m pip install -r mcp_server/requirements.txt
~~~

A instalação precisa ser feita no mesmo Python invocado pela configuração (comando `python`). Se estiver usando ambiente virtual, adapte `command` em ambos os arquivos de configuração para apontar para o Python do ambiente, sem versionar caminhos pessoais.

Por padrão a API é `http://127.0.0.1:8000`; ligue o backend antes de chamar ferramentas. Para a API do Railway, defina na sessão do terminal:

~~~powershell
$env:CLAREZA_API_URL = "https://SUA-API.example.com"
~~~

O endereço precisa ser o do backend FastAPI, não o do frontend Next.js. HTTP externo é rejeitado, exigindo HTTPS.

### Claude Code

O arquivo `.mcp.json` está no repositório; abra a pasta com Claude Code, aprove o servidor quando for solicitado e confira:

~~~powershell
claude mcp list
claude mcp get clareza-no-voto
~~~

Dentro de Claude Code, use `/mcp` para conferir a conexão.

### Codex

O arquivo `.codex/config.toml` está pronto para um projeto confiável. Abra o Codex na raiz do repositório. Caso sua instalação não carregue configuração de projeto, use o registro via CLI:

~~~powershell
codex mcp add clareza_no_voto -- python -m mcp_server.server
codex mcp list
~~~

O comando registrado via CLI depende do diretório atual; prefira a configuração versionada do projeto ou configure um caminho absoluto para um pacote instalado.

## Ferramentas

| Ferramenta | Consulta | Permissão |
|---|---|---|
| `verificar_api` | GET /health | pública |
| `resumo_base` | GET /dados/resumo | pública |
| `buscar_politicos` | GET /busca | pública |
| `listar_politicos` | GET /politicos | pública |
| `consultar_politico` | GET /politicos/{id} | pública |
| `consultar_dados_politico` | votações, gastos, presença, promessas, ética, indicadores, notícias, redes sociais, financiamento, emendas, processos | pública |
| `consultar_ranking` | gastos, presença, fidelidade, emendas, processos, financiamento | pública |
| `consultar_opcoes_filtro` | GET /politicos/opcoes | pública |
| `consultar_municipios` | GET /municipios | pública |
| `consultar_cobertura` | GET /admin/dados/cobertura | admin/leitura |
| `consultar_sincronizacoes` | GET /admin/sincronizacao | admin/leitura |
| `executar_sincronizacao` | POST /admin/sincronizacao/{chave} | admin/escrita |

Exemplos de prompts: "Busque políticos do DF", "Consulte os indicadores de mandato do político de ID 123" e "Quais jobs falharam na última sincronização?". Retornos muito longos são truncados a 50 itens; use paginação ou a própria API quando quiser o conjunto completo. Um registro judicial não equivale a condenação, e números sem contexto não devem ser tratados como nota de mérito.

## Autenticação e proteção de escritas

As consultas públicas funcionam sem credenciais. Para visualizar endpoints administrativos, configure um JWT de acesso de usuário administrador na sessão do terminal:

~~~powershell
$env:CLAREZA_MCP_TOKEN = "SEU_JWT_TEMPORARIO"
~~~

Nunca coloque tokens em arquivos rastreados pelo Git, nem compartilhe em prompts. Tokens de acesso expiram, e a API valida `is_admin`.

Escritas ficam **desabilitadas por padrão**, mesmo com token. Após revisar o impacto de um job e obter aprovação explícita do usuário, ative temporariamente:

~~~powershell
$env:CLAREZA_MCP_ALLOW_WRITES = "1"
~~~

A chamada `executar_sincronizacao` ainda exige o parâmetro `confirmacao="EXECUTAR"` e a permissão de administrador. O disparo retorna de imediato e a execução pode continuar na API; acompanhe o resultado pelo painel. Para bloquear novamente, use `Remove-Item Env:CLAREZA_MCP_ALLOW_WRITES`.

O servidor usa transporte stdio, não expõe uma porta MCP, não aceita endpoints arbitrários e omite corpos brutos dos erros HTTP. As ferramentas retornam o caminho de origem consultado.

## Testes e diagnóstico

~~~powershell
python -m unittest discover -s tests -p "test_mcp_client.py" -v
python -m mcp_server.server
~~~

O segundo comando inicia o servidor stdio e aguarda um cliente, sem imprimir interface HTTP. Os testes usam MockTransport sem contato com a API real.

Se aparecer `No module named mcp`, instale o requirements no Python executado pelo MCP. Se a API estiver indisponível, inicie o backend ou defina `CLAREZA_API_URL` com URL HTTPS válida. Em caso de 401 ou 403, valide o JWT administrador. Se o MCP não aparecer, reinicie a sessão e confira aprovação de projeto e diretório.

Referências: [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk) · [Claude Code MCP](https://code.claude.com/docs/en/mcp) · [Codex MCP](https://developers.openai.com/codex/mcp)
