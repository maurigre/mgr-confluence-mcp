# mgr-confluence-mcp

[![CI](https://github.com/maurigre/mgr-confluence-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/maurigre/mgr-confluence-mcp/actions/workflows/ci.yml)

Este projeto tem duas partes:

- **Servidor MCP** para o Confluence Cloud (REST API v2). Ele lê, cria e atualiza páginas.
- **Skill `mgr-task-planner`**. A partir do contexto do repositório, ela monta o card de uma tarefa
  técnica, mostra para você validar e, só com a sua confirmação, registra a tarefa numerada em uma
  página única do Confluence.

```
seu agente (Claude, Codex, Antigravity, Copilot)
   └─ skill mgr-task-planner ──> servidor MCP mgr-confluence ──> Confluence Cloud
```

O guia completo, com referência das ferramentas, exemplos e solução de problemas, está em
[docs/guide](docs/guide/README.md).

## Requisitos

- Python 3.12 ou superior e `make`.
- Uma conta Atlassian com acesso ao Confluence da empresa.
- Node.js, só se quiser usar o `make inspect` (opcional).

## Passo a passo

### 1. Instalar

Na pasta deste projeto:

```bash
make install
```

Esse comando cria o ambiente virtual `.venv` e instala o projeto nele. Para conferir se a
instalação funcionou, rode `make test`; todos os testes devem passar.

### 2. Gerar o API token

1. Acesse https://id.atlassian.com/manage-profile/security/api-tokens com a mesma conta que você
   usa no Confluence.
2. Clique em **Create API token**. Use a opção **sem escopos**: o token com escopos usa outro
   endereço de API, que este servidor não utiliza.
3. Dê um nome ao token (por exemplo `mgr-confluence-mcp`), escolha a validade e copie o token.
   Ele só é exibido nesse momento.

O token tem as mesmas permissões do seu usuário.

### 3. Gravar as credenciais

```bash
make credentials BASE_URL=https://suaempresa.atlassian.net EMAIL=seu.email@suaempresa.com
```

O comando pede o token. Cole com Ctrl+Shift+V e tecle Enter; nada aparece na tela, e isso é
normal. As credenciais ficam em `~/.config/mgr-confluence/credentials`, com permissão 600, fora de
qualquer repositório. Para trocar um token expirado, rode o comando de novo.

`BASE_URL` e `EMAIL` são opcionais; se você não informar, o comando pergunta. Como o `make` não
repassa opções no formato `--base-url`, use as variáveis acima ou chame o binário direto:
`.venv/bin/mgr-confluence credentials --base-url ... --email ...`.

### 4. Testar a conexão (opcional, somente leitura)

```bash
make inspect
```

O comando abre o MCP Inspector no navegador. Nele:

1. Clique em **Connect**.
2. Vá em **Tools** e escolha `confluence_get_page`.
3. Em `page`, informe o ID ou a URL da página de tarefas.
4. Clique em **Run Tool**.

Se a página voltar, as credenciais estão corretas. Esse teste não grava nada.

### 5. Descobrir o ID da página de tarefas

Abra a página no navegador. O ID é o número que aparece depois de `/pages/` na URL:

```
https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789/Tarefas
                                                       ^^^^^^^^^
```

Links curtos (`/wiki/x/...`) não trazem o ID. Nesse caso, abra a página e copie a URL completa da
barra de endereço.

### 6. Configurar o repositório da aplicação

```bash
make init TARGET=/caminho/do/repo \
  BASE_URL=https://suaempresa.atlassian.net \
  PAGE_ID=123456789 \
  RESPONSIBLE="Seu Nome"
```

| Variável | Obrigatória | Para que serve |
|---|---|---|
| `TARGET` | não (padrão: pasta atual) | Raiz do repositório da aplicação |
| `BASE_URL` | sim | Endereço do Confluence |
| `PAGE_ID` | não | Página onde as tarefas são registradas |
| `RESPONSIBLE` | não | Responsável padrão no título das tarefas |
| `CLIENTS` | não (padrão: todos) | Quais clientes configurar, por exemplo `CLIENTS=claude,copilot` |
| `FORCE=1` | não | Sobrescreve uma configuração `mgr-confluence` já existente |

Os arquivos gerados dependem do cliente:

| Cliente | Configuração do MCP | Skill |
|---|---|---|
| Claude Code | `.mcp.json` | `.claude/skills/mgr-task-planner/` |
| Codex | `.codex/config.toml` (o projeto precisa ser confiável no Codex) | `.agents/skills/mgr-task-planner/` |
| Antigravity | `.agents/mcp_config.json` | `.agents/skills/mgr-task-planner/` |
| Copilot (VS Code) | `.vscode/mcp.json` | `.github/skills/mgr-task-planner/` |

O comando também grava `.mgr-task.json` no repositório. Esse arquivo guarda a página de destino, o
responsável, o status inicial e a ferramenta de especificação. Nenhum arquivo gerado contém
segredo. Outros servidores MCP que já estejam configurados no repositório são preservados.

Os arquivos apontam para o executável deste projeto nesta máquina. Por isso, não mova nem apague
esta pasta e o `.venv` depois de rodar o `init`.

### 7. Usar

1. Abra ou reinicie o seu agente no repositório da aplicação. O servidor MCP é iniciado
   automaticamente pelo cliente; não é preciso rodar `make run`.
2. Peça a tarefa em linguagem natural. No Claude Code também dá para chamar a skill direto com
   `/mgr-task-planner`. Exemplos:
   - "Planeje uma tarefa para ajustar o mapper do client de status de pagamento"
   - "Crie o card a partir desta página: https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123/Regras"
   - "Monte a tarefa com base no conteúdo da pasta docs/pagamentos"
3. A skill analisa o repositório e as fontes e mostra o card. Peça ajustes quantas vezes quiser.
4. Depois que você aprovar o card, ela pergunta o destino: **apenas exibir** ou **exibir e enviar
   ao Confluence**.
5. Se você escolher enviar, ela mostra a página de destino e o número que a tarefa vai receber, e
   só grava depois de uma confirmação final.
6. Se houver Spec Kit (`.specify/`), OpenSpec (`openspec/`) ou mgr-method (`.mgr-core/manifest.json`
   com a skill `spec-create` instalada) no repositório, ela oferece seguir para a especificação.

## Segurança: confirmação antes de gravar

Nada é enviado ao Confluence sem a sua confirmação explícita. A skill exige isso, e as instruções do
servidor MCP repetem a regra para qualquer cliente. Como camada extra, deixe a aprovação manual do
cliente ligada para `confluence_append_task`, `confluence_create_page` e `confluence_update_page`;
não coloque essas ferramentas em listas de aprovação automática.

Erros temporários, como timeout, conflito de versão ou erro 5xx, são tentados de novo até 3 vezes,
e cada chamada é exibida. Erros permanentes, como credencial inválida, falta de permissão ou página
inexistente, não são repetidos.

## Ferramentas MCP

| Ferramenta | O que faz |
|---|---|
| `confluence_get_page` | Lê uma página por ID ou URL (formato `storage`, `atlas_doc_format` ou `view`) |
| `confluence_list_spaces` | Lista os espaços, para descobrir o `space_id` numérico |
| `confluence_create_page` | Cria uma página (em Markdown ou storage) |
| `confluence_update_page` | Substitui o corpo da página; a versão + 1 é aplicada automaticamente |
| `confluence_next_task_number` | Mostra os números de tarefa existentes e o próximo |
| `confluence_append_task` | Acrescenta `N. Título (Responsável - Status)` como H2 ao fim da página |

## Problemas comuns

| Sintoma | Causa provável e solução |
|---|---|
| `make: opção não reconhecida "--base-url"` | Use as variáveis: `make credentials BASE_URL=... EMAIL=...` |
| HTTP 401 | E-mail ou token incorreto, token expirado ou token com escopos. Gere um token sem escopos e rode `make credentials` de novo |
| HTTP 403 | Seu usuário não tem permissão na página ou no espaço |
| HTTP 404 | ID errado ou página sem acesso para o seu usuário |
| "A URL pertence a ..." | A URL é de outro domínio; use o mesmo `BASE_URL` configurado |
| "link curto" | Use a URL completa da página, com `/pages/<id>/` |
| O agente não mostra as ferramentas | Reinicie o cliente no repositório; no Codex, marque o projeto como confiável |
| O servidor encerra com código 2 | Faltam credenciais; rode `make credentials` |
| "certificado SSL do Confluence nao confiavel" | A rede usa proxy de inspeção TLS (por exemplo, Netskope). O servidor já usa as CAs do sistema (`/etc/ssl/certs/ca-certificates.crt` e equivalentes); se a CA da empresa não estiver lá, adicione `CONFLUENCE_CA_BUNDLE=/caminho/ca.pem` em `~/.config/mgr-confluence/credentials` |

## Outras formas de instalar

Por padrão (`--source local`), os arquivos gerados apontam para o executável deste `.venv` e
funcionam só nesta máquina. Quando o projeto estiver em um repositório git ou em um registro de
pacotes, use o binário direto:

```bash
.venv/bin/mgr-confluence init --target /caminho/do/repo --base-url https://suaempresa.atlassian.net \
  --source git --package git+https://.../repo.git@vX.Y.Z
# ou: --source pypi --package mgr-confluence-mcp==X.Y.Z
```

Nos dois casos o cliente executa o servidor com `uvx`, que precisa estar instalado.

As credenciais também podem vir de variáveis de ambiente. A ordem de precedência é:

1. Argumento `--base-url`.
2. Variáveis `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL` e `CONFLUENCE_API_TOKEN`.
3. Arquivo `~/.config/mgr-confluence/credentials`.

O certificado HTTPS é verificado com o arquivo de CAs do sistema operacional, como faz o `curl`,
para funcionar atrás de proxies corporativos de inspeção TLS. Para usar outro arquivo, defina
`CONFLUENCE_CA_BUNDLE`. A verificação nunca é desligada.

## Desenvolvimento

`make help` lista todos os alvos.

| Comando | Função |
|---|---|
| `make install` | Cria o venv e instala com as dependências de desenvolvimento |
| `make test` / `make test-one K=append` | Roda todos os testes / roda os testes filtrados |
| `make lint` / `make format` | Verifica / aplica formatação e lint (ruff) |
| `make check` | Lint, testes e auditoria de vulnerabilidades |
| `make run` | Inicia o servidor MCP via stdio (uso manual; os clientes o iniciam sozinhos) |
| `make inspect` | Abre o MCP Inspector (requer Node) |
| `make build` | Gera o wheel em `dist/` |
| `make clean` | Remove artefatos de build e caches (mantém o venv) |
