# 8. Solução de problemas

## Roteiro de diagnóstico

Siga na ordem; cada passo isola uma camada.

| Passo | Comando | Se falhar |
|---|---|---|
| 1. Instalação | `make test` | Rode `make install` |
| 2. Credenciais | `grep -v '^CONFLUENCE_API_TOKEN=' ~/.config/mgr-confluence/credentials` | Rode `make credentials` |
| 3. Rede e DNS | `curl -sS -o /dev/null -w '%{http_code}\n' https://suaempresa.atlassian.net/wiki/api/v2/spaces?limit=1` | Problema de rede, VPN ou URL |
| 4. Servidor isolado | `make inspect` e `confluence_get_page` | Veja a mensagem na tabela abaixo |
| 5. Agente | `/mcp` (Claude Code) ou lista de servidores do cliente | Veja "Servidor não aparece no agente" |

No passo 3, qualquer código HTTP (inclusive 401 ou 404) significa que a rede está funcionando. Erro
de conexão ou de certificado aponta para rede ou proxy.

## Erros de instalação e configuração

### `make: opção não reconhecida "--base-url"`

**Causa:** o `make` interpreta `--opcao` como opção dele mesmo.

**Correção:** use variáveis: `make credentials BASE_URL=https://... EMAIL=...`, ou chame a CLI
direto: `.venv/bin/mgr-confluence credentials --base-url ... --email ...`.

### `mgr-confluence-mcp: Configuracao invalida ou ausente (...)` e saída com código 2

**Causa:** o servidor não encontrou URL, e-mail ou token. A mensagem lista os campos faltantes,
por exemplo `CONFLUENCE_API_TOKEN: Field required`.

**Correção:** rode `make credentials`. Se usa `--credentials-file`, confira o caminho.

### `CONFLUENCE_BASE_URL deve ser uma URL https`

**Causa:** URL com `http://` ou sem esquema.

**Correção:** use `https://suaempresa.atlassian.net`.

### `CONFLUENCE_CA_BUNDLE deve apontar para um arquivo PEM existente`

**Causa:** o caminho em `CONFLUENCE_CA_BUNDLE` não existe.

**Correção:** corrija o caminho ou remova a linha para usar as CAs do sistema.

### `--package e obrigatorio para source git ou pypi`

**Causa:** `init --source git` ou `--source pypi` sem `--package`.

**Correção:** veja o [capítulo 10](10-distribuicao.md).

## Erros de conexão

### `falha de rede ao acessar o Confluence (ConnectError: ...)`

**Causas:** sem rede, VPN desconectada, DNS ou URL errada.

**Correção:** rode o passo 3 do roteiro. Confira a URL com
`grep '^CONFLUENCE_BASE_URL=' ~/.config/mgr-confluence/credentials`.

### `certificado SSL do Confluence nao confiavel ... CERTIFICATE_VERIFY_FAILED`

**Causa:** proxy de inspeção TLS cuja CA não está no arquivo de CAs do sistema.

**Correção:** veja o [capítulo 3.5](03-credenciais.md#35-proxy-corporativo-e-certificados).
Nunca desligue a verificação de certificado.

### `tempo esgotado (ReadTimeout); a gravacao pode ter sido aplicada`

**Causa:** o Confluence não respondeu a tempo. Em gravações, o conteúdo pode ter sido salvo mesmo
assim.

**Correção:** a skill verifica se a tarefa já existe antes de tentar de novo. Em redes lentas,
aumente `CONFLUENCE_TIMEOUT_SECONDS` no arquivo de credenciais.

## Erros da API

| Mensagem | Causa provável | Correção |
|---|---|---|
| `HTTP 401: credenciais invalidas` | E-mail ou token errado, token expirado, token com escopos, ou API tokens bloqueados pela organização | Gere um token sem escopos e rode `make credentials`; se persistir, consulte o administrador Atlassian |
| `HTTP 403: ... nao tem permissao` | Seu usuário não pode ler ou editar a página ou o espaço | Peça permissão ao dono do espaço |
| `HTTP 404: recurso nao encontrado ou sem permissao de leitura` | ID errado, página apagada ou sem permissão de leitura (o Confluence responde 404 nesse caso) | Confira o ID abrindo a página no navegador |
| `HTTP 413: conteudo grande demais` | A página de tarefas ficou grande demais para uma atualização | Crie uma nova página de tarefas (por exemplo, por ano) e atualize `PAGE_ID` |
| `HTTP 429: limite de requisicoes excedido` | Muitas chamadas em pouco tempo | A skill tenta de novo; se persistir, aguarde alguns minutos |
| `... espaco provavelmente exige aprovacao de conteudo` | O espaço exige aprovação para publicar alterações | Use uma página em um espaço sem aprovação, ou registre a tarefa manualmente |
| `A pagina foi alterada por outra pessoa em 3 tentativas seguidas` | Muitas edições simultâneas na página | Tente de novo em alguns instantes |

## Erros de referência de página

| Mensagem | Correção |
|---|---|
| `A URL pertence a 'outro.site', mas o servidor esta configurado para 'suaempresa.atlassian.net'` | Use uma página do site configurado |
| Mensagem com `link curto` | Abra o link e copie a URL completa, com `/pages/<id>/` |
| `Informe o ID numerico da pagina ou a URL completa do Confluence` | Informe o número da página ou a URL completa |

## Servidor não aparece no agente

| Cliente | Verificação |
|---|---|
| Claude Code | `.claude/settings.local.json` do repositório contém `disabledMcpjsonServers: ["mgr-confluence"]`? Troque por `enabledMcpjsonServers` ([capítulo 4.4](04-configurar-repositorio.md#44-ativar-o-servidor-em-cada-cliente)). Depois `claude mcp list` |
| Codex | O projeto está marcado como confiável? |
| Todos | O agente foi aberto na raiz do repositório onde o `init` rodou? Foi reiniciado depois do `init`? |
| Todos | O caminho em `command` existe? `ls -l /caminho/Confluences/.venv/bin/mgr-confluence-mcp` |

Se a pasta deste projeto foi movida, rode o `init` de novo com `FORCE=1`.

## A formatação no Confluence ficou diferente

| Sintoma | Causa | Correção |
|---|---|---|
| Aparece `<tag>` como texto | HTML bruto no Markdown é escapado por segurança | Use Markdown; para XHTML, use `content_format: "storage"` em `create_page` ou `update_page` |
| Tabela não renderizou | Tabela Markdown sem a linha separadora `\|---\|` | Inclua a linha separadora |
| Bloco de código sem destaque de sintaxe | Linguagem ausente ou com caracteres fora de `A-Z a-z 0-9 # + -` | Use, por exemplo, ` ```java ` |
| Tarefa sem número esperado | H2 anteriores fora do padrão `N. Título` | Corrija os títulos antigos na página |

## Ainda com problema

Reúna, sem incluir o token nem conteúdo sensível da página:

1. A mensagem de erro completa, com o rótulo.
2. A ferramenta e os parâmetros usados.
3. O resultado de `make test` e do passo 3 do roteiro.
