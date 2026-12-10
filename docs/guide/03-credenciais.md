# 3. Credenciais e certificados

O servidor autentica na API do Confluence com **Basic Auth**: o e-mail da conta Atlassian como
usuário e um **API token** como senha. A senha da conta nunca é usada.

## 3.1 Gerar o API token

1. Acesse https://id.atlassian.com/manage-profile/security/api-tokens com a mesma conta que você
   usa no Confluence.
2. Clique em **Create API token**.
3. Dê um nome que identifique o uso, por exemplo `mgr-confluence-mcp`, e escolha a validade.
4. Clique em **Create** e depois em **Copy**. O token só é exibido nesse momento.

**Use o token sem escopos.** A opção "Create API token with scopes" gera um token que só funciona
pelo gateway `api.atlassian.com`, e este servidor chama diretamente
`https://suaempresa.atlassian.net/wiki/api/v2`. Com um token com escopos, o resultado esperado é
HTTP 401.

O token tem exatamente as permissões do seu usuário: o servidor só lê e grava em páginas e espaços
que você já acessa no navegador.

## 3.2 Gravar as credenciais

```bash
make credentials BASE_URL=https://suaempresa.atlassian.net EMAIL=voce@suaempresa.com
```

O comando pede o token:

```
API token (nao sera exibido):
```

Cole com Ctrl+Shift+V e tecle Enter. Nada aparece na tela, e isso é esperado. Ao final:

```
Credenciais gravadas em /home/voce/.config/mgr-confluence/credentials (permissao 600).
```

`BASE_URL` e `EMAIL` são opcionais; o que faltar é perguntado. O token é sempre pedido no prompt
oculto, nunca como parâmetro, para não ficar no histórico do shell nem visível na lista de
processos.

Variações:

| Situação | Comando |
|---|---|
| Responder tudo no prompt | `make credentials` |
| Chamar a CLI diretamente | `.venv/bin/mgr-confluence credentials --base-url https://suaempresa.atlassian.net --email voce@suaempresa.com` |
| Gravar em outro arquivo | `.venv/bin/mgr-confluence credentials --file /caminho/credentials` |

O `make` não repassa opções no formato `--opcao`. `make credentials --email ...` falha com
`opção não reconhecida`; use as variáveis `BASE_URL=` e `EMAIL=`.

### Validações

| Entrada | Regra | Mensagem em caso de erro |
|---|---|---|
| URL | Precisa ser `https`; caminho e barra final são descartados | `CONFLUENCE_BASE_URL deve ser uma URL https ...` |
| E-mail | Precisa conter `@` | `CONFLUENCE_EMAIL deve ser o e-mail da conta Atlassian` |
| Token | Não pode ser vazio | `O API token nao pode ser vazio` |

A URL é normalizada: `https://SuaEmpresa.atlassian.net/wiki/home` vira
`https://suaempresa.atlassian.net`.

## 3.3 O arquivo de credenciais

Local: `~/.config/mgr-confluence/credentials`. Pasta com permissão 700 e arquivo com permissão 600,
ou seja, somente o seu usuário lê. Formato:

```
CONFLUENCE_BASE_URL=https://suaempresa.atlassian.net
CONFLUENCE_EMAIL=voce@suaempresa.com
CONFLUENCE_API_TOKEN=<token>
```

Chaves opcionais que podem ser acrescentadas à mão:

| Chave | Padrão | Uso |
|---|---|---|
| `CONFLUENCE_TIMEOUT_SECONDS` | `30` | Tempo máximo de cada chamada HTTP |
| `CONFLUENCE_CA_BUNDLE` | CAs do sistema | Arquivo PEM de CAs a confiar (ver 3.5) |

Conferir sem exibir o token:

```bash
ls -l ~/.config/mgr-confluence/credentials                                 # -rw-------
grep -v '^CONFLUENCE_API_TOKEN=' ~/.config/mgr-confluence/credentials      # URL e e-mail
grep -c '^CONFLUENCE_API_TOKEN=.\+' ~/.config/mgr-confluence/credentials   # 1 = token presente
```

## 3.4 Ordem de precedência

Quando o mesmo valor aparece em mais de um lugar, vale o primeiro desta lista:

1. Argumento `--base-url` do servidor (é o que os arquivos gerados pelo `init` usam).
2. Variáveis de ambiente `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL`, `CONFLUENCE_API_TOKEN`,
   `CONFLUENCE_TIMEOUT_SECONDS`, `CONFLUENCE_CA_BUNDLE`.
3. Arquivo `~/.config/mgr-confluence/credentials` (ou o indicado em `--credentials-file`).

Variáveis de ambiente são úteis quando um gerenciador de segredos já as injeta. Evite digitar
`export CONFLUENCE_API_TOKEN=...` no terminal: o comando fica no histórico.

## 3.5 Proxy corporativo e certificados

Algumas redes corporativas usam proxies de inspeção TLS (por exemplo, Netskope ou Zscaler). Eles
substituem o certificado do site por um assinado pela CA da empresa, que é instalada no sistema
operacional.

O `curl` usa as CAs do sistema e funciona. O Python, por padrão, usa o pacote `certifi`, que não
contém a CA da empresa, e a conexão falha com `CERTIFICATE_VERIFY_FAILED`.

Por isso o servidor verifica certificados nesta ordem:

1. Arquivo indicado em `CONFLUENCE_CA_BUNDLE`, se existir.
2. Primeiro arquivo de CAs do sistema encontrado, nos caminhos usados pela biblioteca padrão do Go
   (`crypto/x509/root_linux.go`): `/etc/ssl/certs/ca-certificates.crt` (Debian e Ubuntu),
   `/etc/pki/tls/certs/ca-bundle.crt` (Fedora e RHEL), entre outros.
3. `certifi`, se nenhum arquivo do sistema existir.

A verificação nunca é desligada.

### Diagnóstico

Ver quem emitiu o certificado que chega à sua máquina:

```bash
openssl s_client -connect suaempresa.atlassian.net:443 -servername suaempresa.atlassian.net \
  </dev/null 2>/dev/null | grep -E '^ *[0-9] s:|^ *i:'
```

Se o emissor for a sua empresa ou o fornecedor do proxy, e não uma autoridade pública, há
inspeção TLS. Se mesmo assim a conexão falhar, a CA da empresa não está no arquivo do sistema:
peça o arquivo PEM à equipe de infraestrutura e acrescente ao arquivo de credenciais:

```
CONFLUENCE_CA_BUNDLE=/caminho/ca-da-empresa.pem
```

## 3.6 Rotação e revogação

| Situação | O que fazer |
|---|---|
| Token expirou (HTTP 401) | Gere outro e rode `make credentials` de novo; o arquivo é sobrescrito |
| Token pode ter vazado | Revogue em https://id.atlassian.com/manage-profile/security/api-tokens (Revoke), gere outro e grave |
| Parar de usar | Revogue o token e apague `~/.config/mgr-confluence/credentials` |

Nunca coloque o token em chat, commit, `.env` do repositório ou arquivos de configuração do MCP.

## Próximo passo

[4. Configurar um repositório](04-configurar-repositorio.md)
