# 4. Configurar um repositório

O servidor e a skill são usados dentro do repositório da aplicação em que você está trabalhando. O
comando `init` prepara esse repositório para os agentes escolhidos.

## 4.1 Antes de começar: o ID da página de tarefas

Abra no navegador a página do Confluence onde as tarefas serão registradas. O ID é o número depois
de `/pages/` na URL:

```
https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789/Tarefas+do+time
                                                       ^^^^^^^^^
```

Links curtos (`/wiki/x/AbCd`) não trazem o ID. Nesse caso, abra o link e copie a URL completa da
barra de endereço.

Para os primeiros testes, use uma página de teste em vez da página oficial do time.

## 4.2 Rodar o init

```bash
make init TARGET=/caminho/do/repo \
  BASE_URL=https://suaempresa.atlassian.net \
  PAGE_ID=123456789 \
  RESPONSIBLE="Ana Souza" \
  CLIENTS=claude
```

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `BASE_URL` | sim | | Endereço do Confluence |
| `TARGET` | não | pasta atual | Raiz do repositório da aplicação |
| `PAGE_ID` | não | | Página única de tarefas. Sem ela, a skill pergunta a página a cada envio |
| `RESPONSIBLE` | não | | Responsável padrão no título. Sem ela, a skill usa `A definir` |
| `CLIENTS` | não | `claude,codex,antigravity,copilot` | Clientes a configurar, separados por vírgula |
| `FORCE` | não | | `FORCE=1` sobrescreve uma configuração existente |

Configure apenas os clientes que você usa. Assim o repositório não recebe arquivos desnecessários.

Saída de exemplo para todos os clientes:

```
gravado: /caminho/do/repo/.mgr-task.json
gravado: /caminho/do/repo/.mcp.json
gravado: /caminho/do/repo/.codex/config.toml
gravado: /caminho/do/repo/.agents/mcp_config.json
gravado: /caminho/do/repo/.vscode/mcp.json
gravado: /caminho/do/repo/.claude/skills/mgr-task-planner
gravado: /caminho/do/repo/.agents/skills/mgr-task-planner
gravado: /caminho/do/repo/.github/skills/mgr-task-planner
```

Quando algo já existe, a linha é `mantido (ja existe, use --force): ...` e o arquivo não é
alterado.

## 4.3 Arquivos gerados

| Cliente | Configuração do MCP | Skill |
|---|---|---|
| todos | `.mgr-task.json` | |
| Claude Code | `.mcp.json` | `.claude/skills/mgr-task-planner/` |
| Codex | `.codex/config.toml` | `.agents/skills/mgr-task-planner/` |
| Antigravity | `.agents/mcp_config.json` | `.agents/skills/mgr-task-planner/` |
| Copilot (VS Code) | `.vscode/mcp.json` | `.github/skills/mgr-task-planner/` |

Nenhum desses arquivos contém token ou senha.

### `.mgr-task.json`

Lido pela skill (o servidor não usa este arquivo):

```json
{
  "confluence": {
    "base_url": "https://suaempresa.atlassian.net",
    "page_id": "123456789"
  },
  "task": {
    "default_responsible": "Ana Souza",
    "initial_status": "A fazer"
  },
  "spec_tool": "auto"
}
```

| Campo | Uso | Pode editar à mão |
|---|---|---|
| `confluence.page_id` | Página de destino padrão | sim |
| `task.default_responsible` | Responsável no título da tarefa | sim |
| `task.initial_status` | Status no título da tarefa | sim |
| `spec_tool` | `auto` (detecta `.specify/`, `openspec/` ou `.mgr-core/manifest.json` com a skill `spec-create` instalada), `speckit`, `openspec`, `mgr-method` ou `none` | sim |

### `.mcp.json` (Claude Code)

```json
{
  "mcpServers": {
    "mgr-confluence": {
      "command": "/caminho/do/projeto/Confluences/.venv/bin/mgr-confluence-mcp",
      "args": ["--base-url", "https://suaempresa.atlassian.net"]
    }
  }
}
```

### `.codex/config.toml` (Codex)

```toml
[mcp_servers.mgr-confluence]
command = "/caminho/do/projeto/Confluences/.venv/bin/mgr-confluence-mcp"
args = ["--base-url", "https://suaempresa.atlassian.net"]
env_vars = ["CONFLUENCE_BASE_URL", "CONFLUENCE_EMAIL", "CONFLUENCE_API_TOKEN", "CONFLUENCE_CA_BUNDLE"]
```

`env_vars` repassa essas variáveis ao servidor quando elas existirem no ambiente. Sem elas, o
servidor usa o arquivo de credenciais.

### `.agents/mcp_config.json` (Antigravity)

Mesmo formato do `.mcp.json`, com a chave `mcpServers`.

### `.vscode/mcp.json` (Copilot no VS Code)

```json
{
  "servers": {
    "mgr-confluence": {
      "type": "stdio",
      "command": "/caminho/do/projeto/Confluences/.venv/bin/mgr-confluence-mcp",
      "args": ["--base-url", "https://suaempresa.atlassian.net"]
    }
  }
}
```

### Arquivos que já existem

O `init` mescla a configuração: outros servidores MCP já cadastrados no mesmo arquivo são
preservados. Apenas a entrada `mgr-confluence` é criada ou, com `FORCE=1`, substituída.

## 4.4 Ativar o servidor em cada cliente

Depois do `init`, abra ou reinicie o agente na pasta do repositório.

| Cliente | O que fazer | Como conferir |
|---|---|---|
| Claude Code | Aprovar o servidor `mgr-confluence` quando perguntado | `/mcp` mostra o servidor em "Project MCPs" |
| Codex | Marcar o projeto como confiável; config de projeto só é lida em projetos confiáveis | Lista de servidores MCP do Codex |
| Antigravity | Ferramentas não configuradas rodam no modo de pedir aprovação | Painel de MCP do Antigravity |
| Copilot (VS Code) | Iniciar o servidor pelo `.vscode/mcp.json` (o VS Code mostra a ação no próprio arquivo) | Lista de ferramentas do modo agente |

### Claude Code não lista o servidor

O Claude Code pergunta sobre um servidor de `.mcp.json` uma única vez e guarda a resposta em
`.claude/settings.local.json` do repositório. Se a resposta foi não, ou se a pergunta foi fechada,
ele não pergunta de novo e o servidor some do `/mcp`.

Confira o arquivo:

```json
{
  "disabledMcpjsonServers": ["mgr-confluence"]
}
```

Troque por:

```json
{
  "enabledMcpjsonServers": ["mgr-confluence"]
}
```

Mantenha o restante do arquivo, como `permissions`, como está. Reinicie o Claude Code e confira com
`/mcp`. Se ainda não aparecer, rode `claude mcp list` na pasta do repositório.

## 4.5 Aprovação manual das gravações

Os clientes permitem aprovar ferramentas automaticamente. **Não faça isso** com:

- `confluence_append_task`
- `confluence_create_page`
- `confluence_update_page`

Assim, além da confirmação pedida pela skill, o próprio cliente pede permissão antes de cada
gravação. As ferramentas de leitura (`confluence_get_page`, `confluence_list_spaces`,
`confluence_next_task_number`) podem ser aprovadas automaticamente sem risco de alteração no
Confluence.

Exemplo de `.claude/settings.local.json` com leitura liberada e gravação sob aprovação:

```json
{
  "permissions": {
    "allow": [
      "mcp__mgr-confluence__confluence_get_page",
      "mcp__mgr-confluence__confluence_list_spaces",
      "mcp__mgr-confluence__confluence_next_task_number"
    ]
  },
  "enabledMcpjsonServers": ["mgr-confluence"]
}
```

## 4.6 Git do repositório da aplicação

Com `--source local` (padrão), os arquivos apontam para o executável nesta máquina
(`/home/voce/...`). Para outras pessoas do time eles não funcionam. Recomendações:

- Não faça commit desses arquivos.
- Para escondê-los só na sua máquina, sem mexer no `.gitignore` do time:

```bash
cd /caminho/do/repo
printf '.mcp.json\n.mgr-task.json\n.claude/skills/mgr-task-planner/\n' >> .git/info/exclude
```

Inclua também `.codex/`, `.agents/` e `.vscode/mcp.json` se tiver gerado configuração para esses
clientes e eles ainda não forem versionados. Para distribuir ao time, veja o
[capítulo 10](10-distribuicao.md).

Não mova nem apague a pasta deste projeto e o `.venv` depois do `init`: os repositórios
configurados apontam para eles.

## 4.7 Atualizar a configuração

| Mudança | Comando |
|---|---|
| Nova versão da skill | `make init TARGET=... BASE_URL=... CLIENTS=claude FORCE=1` |
| Outra página ou responsável | Edite `.mgr-task.json` ou rode o `init` com `FORCE=1` |
| Adicionar um cliente | `make init TARGET=... BASE_URL=... CLIENTS=codex` (os existentes são mantidos) |

`FORCE=1` substitui a entrada `mgr-confluence`, a skill e o `.mgr-task.json`, mas preserva os
outros servidores MCP dos arquivos de configuração.

## Próximo passo

[5. Usando a skill](05-usando-a-skill.md)
