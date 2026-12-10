# 6. Referência das ferramentas MCP

O servidor `mgr-confluence` expõe 6 ferramentas. Todas aceitam a página como **ID numérico** ou
**URL completa** do mesmo site configurado.

| Ferramenta | Tipo | Anotação MCP |
|---|---|---|
| [`confluence_get_page`](#confluence_get_page) | leitura | `readOnlyHint` |
| [`confluence_list_spaces`](#confluence_list_spaces) | leitura | `readOnlyHint` |
| [`confluence_next_task_number`](#confluence_next_task_number) | leitura | `readOnlyHint` |
| [`confluence_append_task`](#confluence_append_task) | gravação (acrescenta) | `destructiveHint: false` |
| [`confluence_create_page`](#confluence_create_page) | gravação (cria) | `destructiveHint: false` |
| [`confluence_update_page`](#confluence_update_page) | gravação (substitui) | `destructiveHint: true` |

As anotações ajudam os clientes a decidir quando pedir aprovação. `confluence_update_page` é
marcada como destrutiva porque substitui o corpo inteiro da página.

## Referência de página

| Formato aceito | Exemplo |
|---|---|
| ID numérico | `123456789` |
| URL de visualização | `https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789/Titulo` |
| URL de edição | `https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/edit-v2/123456789` |
| URL com `pageId` | `https://suaempresa.atlassian.net/wiki/pages/viewpage.action?pageId=123456789` |

Recusados, antes de qualquer chamada à API:

| Entrada | Motivo |
|---|---|
| URL de outro domínio | O token só é enviado ao site configurado |
| Link curto (`/wiki/x/AbCd`) | Não contém o ID; use a URL completa |
| Texto sem ID | `Informe o ID numerico da pagina ou a URL completa do Confluence` |

## Conteúdo em Markdown

As ferramentas de gravação aceitam Markdown e convertem para o formato *storage* (XHTML) do
Confluence:

| Markdown | Resultado no Confluence |
|---|---|
| `**texto**` | negrito |
| `` `GET /v1/orders` `` | código inline |
| listas `-` e `1.` | listas |
| tabelas `\| a \| b \|` | tabelas |
| `~~texto~~` | tachado |
| bloco ` ```java ` | macro de código com a linguagem |
| HTML bruto, como `<script>` | escapado e exibido como texto |

Exemplo real de conversão:

````markdown
**Tarefas:**
- Expor `GET /v1/orders`.

```java
var x = 1;
```
````

vira:

```xml
<p><strong>Tarefas:</strong></p>
<ul>
<li>Expor <code>GET /v1/orders</code>.</li>
</ul>
<ac:structured-macro ac:name="code"><ac:parameter ac:name="language">java</ac:parameter><ac:plain-text-body><![CDATA[var x = 1;
]]></ac:plain-text-body></ac:structured-macro>
```

Para controle total do resultado, envie `content_format: "storage"` com o XHTML pronto.

---

## confluence_get_page

Lê uma página e devolve metadados, versão e corpo.

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | string | sim | | ID ou URL |
| `body_format` | `storage`, `atlas_doc_format`, `view` | não | `storage` | Formato do corpo |

Exemplo de chamada:

```json
{ "page": "123456789" }
```

Retorno:

```json
{
  "id": "123456789",
  "title": "Tarefas do time",
  "status": "current",
  "space_id": "98765",
  "parent_id": "11111",
  "version": 41,
  "url": "https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789/Tarefas+do+time",
  "body_format": "storage",
  "body": "<h2>1. Listar pedidos (Ana Souza - Entregue)</h2><p>...</p>"
}
```

## confluence_list_spaces

Lista espaços para descobrir o `space_id` numérico, necessário em `confluence_create_page`.

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `keys` | lista de strings | não | | Filtra por chaves de espaço, por exemplo `["ABC"]` |
| `limit` | inteiro de 1 a 250 | não | `25` | Itens por página |
| `cursor` | string | não | | Valor de `next_cursor` da chamada anterior |

```json
{ "keys": ["ABC"] }
```

```json
{
  "spaces": [{ "id": "98765", "key": "ABC", "name": "Time ABC" }],
  "next_cursor": null
}
```

Quando `next_cursor` não é nulo, há mais resultados: chame de novo com `cursor` igual a esse valor.

## confluence_next_task_number

Informa os números de tarefa existentes e o próximo número livre, sem gravar nada.

| Parâmetro | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `page` | string | sim | ID ou URL |

```json
{ "page_id": "123456789", "existing_numbers": [1, 2, 3], "next_number": 4 }
```

Regras de leitura dos títulos:

| H2 na página | Conta como tarefa |
|---|---|
| `1. Listar pedidos (Ana - Entregue)` | sim, número 1 |
| `2) Cancelar pedido` ou `3 - Exportar relatório` | sim (separadores `.`, `)` e `-`) |
| `Visão geral` | não |
| H3 `9. Subtítulo` | não (só H2) |

## confluence_append_task

Acrescenta uma tarefa numerada ao **fim** da página. É a ferramenta usada pela skill.

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | string | sim | | ID ou URL da página única de tarefas |
| `title` | string | sim | | Título **sem** número |
| `content_markdown` | string | sim | | Corpo do card em Markdown, **sem** o título |
| `responsible` | string | não | `A definir` | Responsável no título |
| `status` | string | não | `A fazer` | Status no título |
| `version_message` | string | não | | Mensagem da versão (ver observação) |

Chamada:

```json
{
  "page": "123456789",
  "title": "Ajustar mapper do client de status de pagamento",
  "content_markdown": "**Tipo:** feat\n\n**Descrição:** ...",
  "responsible": "Ana Souza",
  "status": "A fazer"
}
```

Retorno:

```json
{
  "id": "123456789",
  "title": "Tarefas do time",
  "version": 42,
  "url": "https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789/Tarefas+do+time",
  "task_number": 12,
  "task_heading": "12. Ajustar mapper do client de status de pagamento (Ana Souza - A fazer)"
}
```

Funcionamento interno:

```
1. GET da página (corpo storage e versão atual)
2. próximo número = maior N dos H2 + 1
3. corpo novo = corpo atual + <h2>N. Título (Responsável - Status)</h2> + card convertido
4. PUT com versão atual + 1
5. Se o PUT retornar 409:
   - relê a página
   - versão mudou (outra pessoa editou): volta ao passo 2, até 3 tentativas
   - versão não mudou: o espaço exige aprovação de conteúdo; erro permanente
```

Depois de 3 conflitos seguidos, o erro é
`[erro transitorio: pode tentar novamente] HTTP 409: A pagina foi alterada por outra pessoa em 3 tentativas seguidas; tente novamente`.

Observação: a API v2 do Confluence não armazena a mensagem de versão em atualizações (issue
pública CONFCLOUD-75534). O parâmetro é enviado, mas pode não aparecer no histórico.

## confluence_create_page

Cria e publica uma página.

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `space_id` | string | sim | | ID **numérico** do espaço (use `confluence_list_spaces`) |
| `title` | string | sim | | Título da página |
| `content` | string | sim | | Corpo |
| `content_format` | `markdown` ou `storage` | não | `markdown` | Formato de `content` |
| `parent` | string | não | | ID ou URL da página-mãe |

```json
{
  "space_id": "98765",
  "title": "Tarefas do time - 2027",
  "content": "Página de tarefas do time.",
  "parent": "11111"
}
```

Retorna os mesmos metadados de `confluence_get_page`, sem o corpo.

## confluence_update_page

Substitui **o corpo inteiro** da página. A versão é incrementada automaticamente.

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | string | sim | | ID ou URL |
| `content` | string | sim | | Novo corpo completo |
| `content_format` | `markdown` ou `storage` | não | `markdown` | Formato de `content` |
| `title` | string | não | título atual | Novo título |
| `version_message` | string | não | | Mensagem da versão |

Tudo o que não estiver em `content` é removido da página (o histórico de versões do Confluence
permite restaurar). Para acrescentar tarefas, use sempre `confluence_append_task`.

---

## Erros

Toda mensagem de erro começa com um rótulo:

| Situação | Rótulo | Mensagem (resumo) |
|---|---|---|
| 400 | permanente | `requisicao invalida` |
| 401 | permanente | `credenciais invalidas: confira CONFLUENCE_EMAIL e CONFLUENCE_API_TOKEN` |
| 403 | permanente | `o usuario autenticado nao tem permissao para este recurso` |
| 404 | permanente | `recurso nao encontrado ou sem permissao de leitura` |
| 408 | transitório | `tempo de resposta esgotado no Confluence` |
| 409 | transitório | `conflito ao salvar (versao desatualizada ou aprovacao de conteudo exigida)` |
| 413 | permanente | `conteudo grande demais para a API` |
| 429 | transitório | `limite de requisicoes excedido` |
| 5xx | transitório | `erro no servidor do Confluence` |
| Timeout | transitório | `tempo esgotado (...); a gravacao pode ter sido aplicada` |
| Rede | transitório | `falha de rede ao acessar o Confluence (...)` |
| Certificado | permanente | `certificado SSL do Confluence nao confiavel ...` |
| Aprovação exigida | permanente | `... o espaco provavelmente exige aprovacao de conteudo` |
| Referência inválida | permanente | Mensagem da validação da página |

Os rótulos completos são `[erro transitorio: pode tentar novamente]` e
`[erro permanente: nao repetir]`. Mensagens de erro nunca contêm o token.

## Fonte das informações da API

Endpoints, campos e códigos de resposta foram conferidos no OpenAPI oficial da API v2 do
Confluence Cloud: https://dac-static.atlassian.com/cloud/confluence/openapi-v2.v3.json

| Operação | Endpoint |
|---|---|
| Ler página | `GET /wiki/api/v2/pages/{id}?body-format=storage` |
| Criar página | `POST /wiki/api/v2/pages` |
| Atualizar página | `PUT /wiki/api/v2/pages/{id}` |
| Listar espaços | `GET /wiki/api/v2/spaces` |

## Próximo passo

[7. Testando com o MCP Inspector](07-inspector.md)
