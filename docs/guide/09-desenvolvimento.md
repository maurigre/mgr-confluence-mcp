# 9. Desenvolvimento

## Estrutura do código

```
src/mgr_confluence_mcp/
├── server.py      Servidor MCP: registra as ferramentas e converte erros em ToolError
├── service.py     Casos de uso: get/create/update de página, numeração e append de tarefa
├── client.py      Único ponto que fala HTTP: httpx, Basic Auth, /wiki/api/v2, rótulos de erro
├── config.py      Settings (pydantic-settings), precedência, CAs do sistema
├── pages.py       Funções puras: ID/URL -> page id, recusa de host diferente
├── storage.py     Funções puras: Markdown -> XHTML storage, macro de código
├── tasks.py       Funções puras: leitura dos H2, próximo número, título da tarefa
├── cli.py         CLI mgr-confluence: credentials e init
├── installer.py   Geração das configurações por cliente e cópia da skill
└── skills/mgr-task-planner/SKILL.md
```

Dependências entre módulos:

```
server ─► service ─► client ─► config
             │
             ├─► pages
             ├─► storage
             └─► tasks
cli ─► installer
cli ─► config
```

As funções puras (`pages`, `storage`, `tasks`) não fazem I/O e concentram as regras testáveis.
`client` é o único módulo que conhece HTTP; `service` orquestra e não conhece MCP; `server` só
adapta o serviço ao protocolo.

## Stack

| Biblioteca | Uso |
|---|---|
| `mcp` 2.x | SDK do Model Context Protocol (`mcp.server.mcpserver.MCPServer`) |
| `httpx` | Cliente HTTP assíncrono |
| `pydantic-settings` | Configuração a partir de ambiente e arquivo |
| `markdown-it-py` | Conversão de Markdown (preset CommonMark, HTML desabilitado) |
| `pytest`, `pytest-asyncio`, `respx` | Testes e simulação de HTTP |
| `ruff` | Lint e formatação |
| `pip-audit` | Vulnerabilidades conhecidas nas dependências |

No SDK `mcp` 2.x, `FastMCP` passou a se chamar `MCPServer` e os atributos dos tipos são snake_case
(`input_schema`, `read_only_hint`, `is_error`).

## Comandos

| Comando | Função |
|---|---|
| `make help` | Lista todos os alvos |
| `make install` | Cria o venv e instala com dependências de desenvolvimento |
| `make test` | Todos os testes, incluindo o de integração stdio |
| `make test-one K=append` | Testes cujo nome contém `append` |
| `.venv/bin/pytest -q tests/test_service.py` | Um arquivo de testes |
| `make lint` | `ruff check` e `ruff format --check` |
| `make format` | Formata e aplica correções seguras |
| `make audit` | `pip-audit` |
| `make check` | Lint, testes e auditoria |
| `make run` | Inicia o servidor via stdio (Ctrl+C para sair) |
| `make inspect` | MCP Inspector |
| `make build` | Gera o wheel em `dist/` |
| `make clean` | Remove artefatos e caches (mantém o venv) |

## Testes

| Arquivo | Cobre |
|---|---|
| `test_config.py` | Normalização de URL, precedência, validações, CA bundle, ausência do token em erros |
| `test_pages.py` | Formatos de referência aceitos e recusados |
| `test_storage.py` | Conversão de Markdown, escape de HTML, macro de código, CDATA |
| `test_tasks.py` | Leitura de H2, numeração, título da tarefa |
| `test_service.py` | Chamadas HTTP simuladas, 409 e concorrência, rótulos de erro, certificado |
| `test_installer.py` | Arquivos gerados por cliente, mesclagem, `--force`, fontes git e pypi |
| `test_cli.py` | Gravação de credenciais com permissão 600, `init` pela CLI |
| `test_stdio_integration.py` | Sobe o servidor real via stdio e lista as ferramentas |

Convenções:

- Nomes `test_should_...`, sem comentários dentro dos testes.
- HTTP sempre simulado com `respx`; nenhum teste acessa o Confluence real.
- A fixture `conftest.py` limpa as variáveis `CONFLUENCE_*` do ambiente para isolar os testes.

Exemplo de teste de serviço:

```python
@respx.mock
async def test_should_report_untrusted_certificate_as_permanent_with_ca_bundle_hint(service):
    respx.get(PAGE_URL).mock(
        side_effect=httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate")
    )
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is False
    assert "CONFLUENCE_CA_BUNDLE" in str(error.value)
```

## Integração contínua

O workflow `.github/workflows/ci.yml` roda em todo push na `main`, em tags `v*` e em pull requests,
com Python 3.12 e 3.13. Etapas: `make install`, `make lint`, `make test`, `make audit` e
`make build`.

- As actions são fixadas por SHA de commit, com a versão em comentário, conforme o guia de
  segurança do GitHub Actions. Ao atualizar uma action, troque o SHA e o comentário juntos.
- O token do workflow tem apenas permissão de leitura (`contents: read`).
- Antes de criar uma tag de versão, confirme que o CI da `main` está verde.

## Regras do projeto

- **API:** antes de usar um endpoint ou campo novo, confira no OpenAPI oficial
  (https://dac-static.atlassian.com/cloud/confluence/openapi-v2.v3.json). As páginas HTML da
  referência precisam de JavaScript e não servem para leitura automatizada.
- **Segredos:** o token nunca vai para arquivos do repositório, logs ou mensagens de erro. Use
  `SecretStr` e não inclua valores de entrada em mensagens de validação.
- **TLS:** nunca use `verify=False`. Para CAs adicionais, use `CONFLUENCE_CA_BUNDLE`.
- **Erros:** novos erros esperados devem ser `ConfluenceError` com `transient` correto, ou exceções
  tratadas em `server._call` (que as rotula como permanentes).
- **Exemplos:** use nomes genéricos, sem relação com produtos ou projetos reais.
- **Skill:** escrita em pt-BR com acentuação correta. A pasta `exemplos/` contém documento de
  terceiros, fica no `.gitignore` e serve apenas de referência de formatação.

## Como adicionar uma ferramenta

1. **Cliente:** se precisar de um endpoint novo, adicione o método em `client.py`, conferindo o
   OpenAPI.
2. **Serviço:** implemente o caso de uso em `service.py`, recebendo a página por `parse_page_id`.
3. **Servidor:** registre em `build_server` com `@server.tool(annotations=...)`:
   - `READ_ONLY` para leitura;
   - `WRITE` para gravação que não apaga conteúdo;
   - `OVERWRITE` para gravação que substitui conteúdo.
4. **Testes:** cubra sucesso e erros em `test_service.py` e inclua o nome na lista do
   `test_stdio_integration.py`.
5. **Skill e documentação:** se a ferramenta grava, inclua-a nas regras de "Confirmação de escrita"
   do `SKILL.md`, no [capítulo 6](06-ferramentas-mcp.md) e na seção de segurança do README.
6. Rode `make check`.

## Como alterar a skill

1. Edite `src/mgr_confluence_mcp/skills/mgr-task-planner/SKILL.md`.
2. Mantenha o frontmatter (`name` e `description`); a descrição é o que faz o agente carregar a
   skill.
3. Rode `make test` (o instalador copia a skill nos testes).
4. Reinstale nos repositórios com `make init ... FORCE=1`.
