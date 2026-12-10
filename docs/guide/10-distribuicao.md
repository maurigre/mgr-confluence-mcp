# 10. Distribuição

O `init` suporta três origens para o servidor, escolhidas por `--source`.

| Origem | Comando executado pelo agente | Quando usar |
|---|---|---|
| `local` (padrão) | Executável absoluto deste `.venv` | Uso pessoal nesta máquina |
| `git` | `uvx --from <url git> mgr-confluence-mcp` | Projeto publicado em um repositório git |
| `pypi` | `uvx <pacote==versão>` | Pacote publicado em um registro (PyPI ou registro interno) |

As origens `git` e `pypi` exigem o `uv` instalado em cada máquina que for usar o servidor. As
credenciais continuam individuais: cada pessoa roda `mgr-confluence credentials` na própria
máquina.

## Local

```bash
make init TARGET=/caminho/do/repo BASE_URL=https://suaempresa.atlassian.net
```

Os arquivos gerados contêm o caminho absoluto deste projeto e só funcionam nesta máquina. Não os
inclua em commits.

## Git

Depois de publicar o projeto em um repositório git, com uma tag de versão:

```bash
.venv/bin/mgr-confluence init \
  --target /caminho/do/repo \
  --base-url https://suaempresa.atlassian.net \
  --clients claude \
  --source git \
  --package git+https://github.com/usuario/mgr-confluence-mcp.git@v0.1.0
```

`.mcp.json` gerado:

```json
{
  "mcpServers": {
    "mgr-confluence": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/usuario/mgr-confluence-mcp.git@v0.1.0",
        "mgr-confluence-mcp",
        "--base-url",
        "https://suaempresa.atlassian.net"
      ]
    }
  }
}
```

Como o arquivo não contém caminhos locais nem segredos, ele pode ser versionado no repositório da
aplicação para todo o time.

Fixe sempre uma tag (`@v0.1.0`) em vez de um branch: assim todos executam a mesma versão, e uma
alteração no branch não muda o comportamento sem revisão.

## Registro de pacotes

Gere o pacote:

```bash
make build      # dist/mgr_confluence_mcp-0.1.0-py3-none-any.whl
```

Publique no registro (com `uv`: `uv publish --publish-url <url do registro>`) e configure:

```bash
.venv/bin/mgr-confluence init \
  --target /caminho/do/repo \
  --base-url https://suaempresa.atlassian.net \
  --source pypi \
  --package mgr-confluence-mcp==0.1.0
```

Para um registro interno, cada máquina precisa saber onde buscar o pacote. Configure o índice do
`uv` (variável `UV_INDEX_URL` ou arquivo de configuração do `uv`) e guarde as credenciais do
registro em `~/.netrc`, nunca no repositório.

## Versionamento

| Mudança | Versão |
|---|---|
| Correção sem mudar ferramentas ou parâmetros | patch (0.1.0 → 0.1.1) |
| Nova ferramenta ou parâmetro opcional | minor (0.1.0 → 0.2.0) |
| Remoção ou mudança incompatível de ferramenta | major |

A versão fica em `pyproject.toml`. Depois de publicar, atualize a tag ou a versão nos repositórios
das aplicações com `init ... --force`.
