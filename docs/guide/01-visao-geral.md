# 1. Visão geral

## O problema que o projeto resolve

Escrever tarefas técnicas bem definidas dá trabalho: é preciso entender o repositório, ler a
documentação de negócio, separar o que é fato do que é suposição e registrar tudo em um padrão
consistente. Depois, ainda é preciso copiar a tarefa para o Kanban e para o Confluence, mantendo a
numeração em ordem.

O projeto automatiza essa parte sem tirar o controle de você: o agente monta o card, você revisa e
aprova, e só então ele é registrado.

## Componentes

| Componente | O que é | Onde fica |
|---|---|---|
| **Servidor MCP `mgr-confluence`** | Programa que expõe 6 ferramentas para ler, criar e atualizar páginas do Confluence Cloud | `src/mgr_confluence_mcp/` (executável `mgr-confluence-mcp`) |
| **Skill `mgr-task-planner`** | Instruções que ensinam o agente a planejar tarefas e usar o servidor com segurança | `src/mgr_confluence_mcp/skills/mgr-task-planner/SKILL.md` |
| **CLI `mgr-confluence`** | Comandos `credentials` (grava credenciais) e `init` (configura um repositório) | `src/mgr_confluence_mcp/cli.py` |
| **Makefile** | Atalhos para instalar, testar, inspecionar e configurar | `Makefile` |

## Como as peças se conectam

```
 Você
  │  "planeje uma tarefa para ..."
  ▼
 Agente (Claude Code, Codex, Antigravity, Copilot)
  │  segue a skill mgr-task-planner (.claude/skills, .agents/skills ou .github/skills)
  │  lê .mgr-task.json (página de destino, responsável, status)
  ▼
 Servidor MCP mgr-confluence  (iniciado pelo agente via stdio)
  │  lê credenciais de ~/.config/mgr-confluence/credentials
  ▼
 Confluence Cloud  (https://suaempresa.atlassian.net/wiki/api/v2)
```

- **MCP (Model Context Protocol)** é o protocolo pelo qual o agente descobre e chama ferramentas
  externas. O agente inicia o servidor como um processo local e conversa com ele pela entrada e
  saída padrão (transporte `stdio`).
- **Skill** é um arquivo `SKILL.md` no formato aberto Agent Skills, lido pelos quatro clientes
  suportados. Ela define o fluxo, as regras de redação e as regras de segurança.

## O que cada parte decide

| Decisão | Quem decide |
|---|---|
| Conteúdo e estrutura do card | A skill, com a sua validação |
| Se o card vai para o Confluence | Você, com confirmação explícita |
| Número da tarefa | O servidor, no momento da gravação, a partir dos títulos H2 da página |
| Credenciais e endereço do Confluence | Você, uma vez, com `make credentials` |
| Página de destino padrão | Você, no `make init` (`PAGE_ID`), gravada em `.mgr-task.json` |

## Como a numeração funciona

Todas as tarefas ficam em **uma única página**. Cada tarefa é um título de nível 2 (H2) no formato:

```
N. Título da tarefa (Responsável - Status)
```

Ao registrar uma tarefa, o servidor lê a página, encontra o maior `N` entre os H2 que começam com
número e usa `N + 1`. Títulos H2 sem número (como "Visão geral") e títulos de outros níveis são
ignorados. Exemplo:

| H2 existentes na página | Próximo número |
|---|---|
| (nenhum) | 1 |
| `1. Listar pedidos (Ana - Entregue)`, `Visão geral`, `2) Cancelar pedido` | 3 |
| `5. Tarefa A`, `2. Tarefa B` | 6 |

Se outra pessoa registrar uma tarefa entre a leitura e a gravação, o Confluence recusa a gravação
por versão desatualizada (HTTP 409). O servidor relê a página, recalcula o número e tenta de novo,
até 3 vezes. Detalhes no [capítulo 6](06-ferramentas-mcp.md#confluence_append_task).

## Princípios de segurança

- **Nada é gravado sem confirmação.** A skill mostra o card e a página de destino e pede
  confirmação explícita antes de cada gravação. As instruções do servidor repetem essa regra para
  qualquer cliente.
- **O token nunca fica em repositório.** Os arquivos gerados pelo `init` não contêm segredos; o
  token fica em `~/.config/mgr-confluence/credentials`, com permissão 600, e não aparece em
  mensagens de erro.
- **Só o site configurado.** URLs de página de outro domínio são recusadas antes de qualquer
  chamada, para que o token nunca seja enviado a outro servidor.
- **Verificação de certificado sempre ligada.** Funciona atrás de proxies corporativos de
  inspeção TLS usando as CAs do sistema, sem desligar a verificação.
- **HTML bruto é escapado.** Conteúdo em Markdown não consegue injetar HTML ou scripts na página.
