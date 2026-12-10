# Guia do mgr-confluence-mcp

Este guia explica como instalar, configurar e usar o servidor MCP **mgr-confluence** e a skill
**mgr-task-planner**, com exemplos reais gerados pelo próprio projeto.

## Para quem é

- **Quem vai usar a skill** para planejar tarefas e registrá-las no Confluence: leia os capítulos 1 a 5.
- **Quem vai dar suporte ou investigar problemas**: capítulos 6 a 8.
- **Quem vai manter ou evoluir o projeto**: capítulos 9 e 10.

## Sumário

| Capítulo | Conteúdo |
|---|---|
| [1. Visão geral](01-visao-geral.md) | O que é, componentes, como as peças se conectam |
| [2. Instalação](02-instalacao.md) | Requisitos, instalação e verificação |
| [3. Credenciais e certificados](03-credenciais.md) | API token, gravação segura, proxy corporativo |
| [4. Configurar um repositório](04-configurar-repositorio.md) | `make init`, arquivos gerados, aprovação em cada cliente |
| [5. Usando a skill](05-usando-a-skill.md) | Fluxo completo com exemplos de pedidos e de cards |
| [6. Referência das ferramentas MCP](06-ferramentas-mcp.md) | Parâmetros, retornos e exemplos de cada ferramenta |
| [7. Testando com o MCP Inspector](07-inspector.md) | Validar conexão e ferramentas sem um agente |
| [8. Solução de problemas](08-solucao-de-problemas.md) | Erros conhecidos, causa e correção |
| [9. Desenvolvimento](09-desenvolvimento.md) | Estrutura do código, testes, padrões do projeto |
| [10. Distribuição](10-distribuicao.md) | Execução local, git e registro de pacotes |

## Caminho rápido

Para quem já sabe o que está fazendo:

```bash
make install
make credentials BASE_URL=https://suaempresa.atlassian.net EMAIL=voce@suaempresa.com
make inspect        # opcional: teste somente leitura
make init TARGET=/caminho/do/repo BASE_URL=https://suaempresa.atlassian.net \
  PAGE_ID=123456789 RESPONSIBLE="Seu Nome" CLIENTS=claude
```

Em seguida, abra o agente no repositório e peça: "planeje uma tarefa para ...".

## Convenções deste guia

- `suaempresa.atlassian.net`, `123456789` e nomes como "Ana Souza" são valores de exemplo. Troque
  pelos seus.
- Blocos `bash` são comandos para rodar no terminal, a partir da pasta deste projeto, salvo quando
  indicado.
- Mensagens do servidor aparecem sem acento (por exemplo, `nao`), exatamente como são exibidas.
