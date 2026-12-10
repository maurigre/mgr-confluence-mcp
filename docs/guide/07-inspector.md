# 7. Testando com o MCP Inspector

O MCP Inspector é a ferramenta oficial do Model Context Protocol para testar servidores MCP por uma
interface web, sem depender de um agente. Use-o para:

- confirmar que credenciais e certificado estão corretos;
- ver as ferramentas e seus parâmetros;
- reproduzir um erro relatado pela skill.

## Iniciar

```bash
make inspect
```

O Makefile fixa a versão do Inspector (`@modelcontextprotocol/inspector@2.18.0`) e já passa o
executável do servidor. Saída esperada:

```
Starting MCP inspector...

MCP Inspector Web is up and running at:
   http://127.0.0.1:6274?MCP_INSPECTOR_API_TOKEN=<token local>
...
Opening browser...
```

- O navegador abre sozinho. Se não abrir, copie a URL **completa**, com o
  `MCP_INSPECTOR_API_TOKEN`; sem ele o Inspector recusa a conexão.
- Esse token protege só a interface local do Inspector e muda a cada execução. Ele não é o seu
  token do Confluence.
- O aviso `npm warn EBADENGINE` indica Node abaixo de 22.23.4. O Inspector roda mesmo assim; se
  algo falhar dentro dele, atualize o Node.

## Conectar

1. Confirme o transporte **STDIO** e o comando apontando para
   `.../Confluences/.venv/bin/mgr-confluence-mcp`.
2. Clique em **Connect**.
3. Abra **Tools** e liste as ferramentas. Devem aparecer 6, todas começando com `confluence_`.

Se a conexão falhar logo no início, o servidor provavelmente não encontrou as credenciais e
encerrou com código 2. Rode `make credentials`.

## Roteiro de verificação (somente leitura)

| Passo | Ferramenta | Entrada | Resultado esperado |
|---|---|---|---|
| 1 | `confluence_get_page` | `page`: ID da página de tarefas | Título, versão, link e corpo da página |
| 2 | `confluence_next_task_number` | `page`: mesmo ID | `existing_numbers` e `next_number` coerentes com a página |
| 3 | `confluence_list_spaces` | `keys`: `["ABC"]` | O espaço da página, com `id` numérico |
| 4 | `confluence_get_page` | `page`: URL de outro domínio | Erro `[erro permanente: nao repetir] A URL pertence a ...`, sem chamada à API |

Se os quatro passos se comportarem como esperado, o servidor está pronto para os agentes.

## Testar uma gravação com segurança

As ferramentas de gravação alteram o Confluence de verdade. Se quiser testá-las pelo Inspector:

1. Crie à mão uma página de teste no seu espaço pessoal.
2. Use apenas o ID dessa página.
3. Comece por `confluence_append_task` com um título como `Teste de integração` e um conteúdo curto.
4. Confira o resultado no Confluence e apague a página de teste ao final.

Nunca teste `confluence_update_page` em uma página real: ela substitui o corpo inteiro.

## Encerrar

Ctrl+C no terminal em que o `make inspect` está rodando. Depois de mudar o código do servidor,
encerre e inicie o Inspector de novo para carregar a nova versão.

## Próximo passo

[8. Solução de problemas](08-solucao-de-problemas.md)
