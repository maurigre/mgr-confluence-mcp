# 5. Usando a skill

A skill **mgr-task-planner** transforma um pedido, uma página do Confluence ou uma pasta de
documentos em um card de tarefa técnica, verificável e fundamentado. Ela planeja e registra a
tarefa; ela não implementa código.

## 5.1 Como chamar

No agente, dentro do repositório configurado:

- **Linguagem natural:** "planeje uma tarefa para ...", "crie o card para ...". O agente carrega a
  skill pela descrição dela.
- **No Claude Code:** `/mgr-task-planner` seguido do pedido.

## 5.2 Fontes de entrada

A skill aceita uma ou mais fontes no mesmo pedido.

| Fonte | Exemplo de pedido | O que a skill faz |
|---|---|---|
| Texto | "Planeje uma tarefa para validar o CPF do cliente no cadastro" | Usa o texto e o contexto do repositório |
| Página do Confluence | "Crie a tarefa a partir de https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/555/Regras+de+desconto" | Lê a página com `confluence_get_page` |
| Pasta local | "Monte a tarefa com base na pasta docs/pagamentos" | Lê os arquivos de texto relevantes |
| Combinação | "Use a página 555 e o código em src/main/java/.../payment para planejar a correção do bug de arredondamento" | Cruza as fontes |

Na leitura de pastas, a skill ignora binários, dependências, saídas de build e arquivos de segredo
(`.env`, chaves, credenciais), e nunca reproduz segredos no card.

## 5.3 O fluxo, passo a passo

```
 1. Contexto do repositório   → stack, arquitetura, convenções
 2. Fontes de entrada         → texto, página, pasta
 3. Análise                   → regras de negócio, contratos, lacunas
 4. Classificação             → feat, fix, refactor, chore, ci, docs, test, perf, build
 5. Redação                   → card na estrutura padrão
 6. Revisão                   → consistência, segurança, nada inventado
 7. Validação com você        → Aprovar ou Ajustar (repete até aprovar)
 8. Destino                   → Apenas exibir ou Exibir e enviar ao Confluence
 9. Especificação             → Spec Kit, OpenSpec ou mgr-method (opcional)
```

### Passos 1 a 6: análise e redação

A skill lê `AGENTS.md`, `CLAUDE.md`, `README` e os arquivos de build (`pom.xml`, `build.gradle`,
`package.json`, `pyproject.toml`) para entender a stack e as convenções. Ela separa o que está
escrito nas fontes do que é inferido: inferências vão para **Observações**, e lacunas são marcadas
com `[A CONFIRMAR]`.

Decisões técnicas no card precisam de base, nesta ordem: contexto verificável (seu pedido, fontes,
código), obras de referência reconhecidas (por exemplo, Evans para DDD, Fowler para refatoração,
OWASP para segurança) e documentação oficial. A skill não inventa classes, endpoints, campos,
números ou regras de negócio.

### Passo 7: validação

A skill exibe o card completo e pergunta se você quer **Aprovar** ou **Ajustar**. Exemplos de
ajuste:

- "Troque o tipo para fix e inclua o passo de reprodução do bug."
- "Remova a parte de cache; isso fica para outra tarefa."
- "O responsável é o Bruno."
- "Adicione um critério para o caso de lista vazia."

A cada ajuste, o card completo é exibido de novo. Nada avança enquanto você não aprovar.

### Passo 8: destino

Depois da aprovação, a skill pergunta:

- **Apenas exibir:** o card fica na conversa, pronto para copiar ao Kanban. Nada é gravado.
- **Exibir e enviar ao Confluence:** a skill:
  1. lê a página de destino (`confluence_get_page`) e mostra o título e o link;
  2. consulta o próximo número (`confluence_next_task_number`) e mostra o título previsto;
  3. pede a **confirmação final**;
  4. só então chama `confluence_append_task`, mostrando a chamada e a resposta;
  5. informa o número atribuído e o link da página.

O número atribuído pode diferir do previsto se outra pessoa registrou uma tarefa no intervalo.

### Passo 9: especificação

Se o repositório tiver Spec Kit (`.specify/`), OpenSpec (`openspec/`) ou
[mgr-method](https://github.com/maurigre/mgr-method) (`.mgr-core/manifest.json` com a skill
`spec-create` instalada), a skill oferece seguir para a especificação.

O manifesto sozinho não basta: ele pode sobrar de uma instalação removida. Nesse caso a skill não
considera o mgr-method detectado e só menciona que há uma instalação residual em `.mgr-core/`,
sem alterar nada.

Ações por ferramenta:

| Ferramenta | O que a skill faz |
|---|---|
| GitHub Spec Kit | Executa `/speckit.specify` com Descrição, Critérios de Aceite, Premissas e regras (o quê e por quê). Classes e Tarefas ficam como entrada para `/speckit.plan` |
| OpenSpec | Usa `openspec-propose` com o card completo e um nome de change em kebab-case |
| mgr-method | Usa a skill `spec-create` com o card como brief (detalhes abaixo) |
| Mais de uma | Pergunta qual usar, listando as detectadas |
| Nenhuma | Entrega apenas o card |

A skill confirma com você antes de iniciar e inclui o número da tarefa no Confluence para
rastreabilidade. Para chore, ci ou docs pequenos, ela oferece pular esta etapa.

### Encaminhamento para o mgr-method

O [mgr-method](https://github.com/maurigre/mgr-method) conduz a feature do brief à entrega com a
skill `spec-create`. A skill mgr-task-planner faz a ponte assim:

1. **Constituição:** a `spec-create` procura `docs/sdd/CONSTITUTION.md` e para sem ele. A skill
   verifica os dois lugares onde a constituição costuma estar:

   | Situação | O que a skill faz |
   |---|---|
   | `docs/sdd/CONSTITUTION.md` existe | Segue |
   | Só `CONSTITUTION.md` na raiz | Avisa que a `spec-create` vai parar e pergunta se você quer movê-la para `docs/sdd/`; não move nada sozinha |
   | Nenhum dos dois | Oferece rodar a `spec-init`, que cria a constituição com análise do projeto e revisão humana |
2. **Tipo de mudança:** converte o tipo do card para o vocabulário da `spec-create`:

   | Tipo do card | Tipo na `spec-create` |
   |---|---|
   | `feat` | new feature |
   | `fix` | bugfix |
   | `refactor` | refactor (no behavior change) |
   | demais tipos, ou mudança que altera comportamento ou quebra contrato | a skill pergunta: behavior change, breaking change ou outro |

3. **Brief:** entrega o card aprovado como brief, com o número da tarefa no Confluence. A
   `spec-create` grava o brief literalmente em `specs/<feature>/01-brief.md`.
4. **Daí em diante:** slug da feature, princípios da constituição e checkpoints são conduzidos pela
   própria `spec-create`.

Se `spec_tool` for `mgr-method` e o repositório não tiver `.mgr-core/manifest.json`, a skill
informa que o mgr-method não está instalado, mostra o comando oficial
(`npx mgr-method@latest install`) e entrega apenas o card. Ela nunca instala ferramentas sozinha.

Exemplo, em um repositório com `.specify/` e o mgr-method instalado (manifesto e `spec-create`):

```
Ferramentas de especificação detectadas: GitHub Spec Kit (.specify/) e mgr-method
(.mgr-core/manifest.json e skill spec-create). Qual delas usar para a tarefa 12?

> mgr-method

A constituição está em CONSTITUTION.md, na raiz do repositório, mas a spec-create do mgr-method
procura docs/sdd/CONSTITUTION.md e vai parar sem ela. Deseja mover o arquivo para docs/sdd/?
```

Para não ser perguntado a cada tarefa, fixe a escolha em `.mgr-task.json`:
`"spec_tool": "mgr-method"`.

## 5.4 Estrutura do card

```
## 12. Título em português (Responsável - Status)

**Tipo:** feat | fix | refactor | perf | test | docs | build | ci | chore
**Descrição:** objetivo, contexto e resultado esperado.
**Classes impactadas/criadas:** componentes identificados.
**Tarefas:** ações técnicas, iniciadas por verbo no infinitivo.
**Critérios de Aceite:** resultados verificáveis, incluindo sucesso, ausência de dados e falha.
**Premissas:** regras e restrições confirmadas.
**Dependências:** dependências e alinhamentos.
**Observações:** decisões pendentes, inferências e itens [A CONFIRMAR].
**Referências:** fontes de entrada e obras que sustentam decisões.
```

Obrigatórios: Título, Tipo, Descrição, Tarefas e Critérios de Aceite. Seções opcionais vazias são
omitidas. Componentes aparecem em **negrito**; endpoints, tabelas, campos, parâmetros e enums em
código inline; dados tabulares em tabelas.

## 5.5 Exemplo completo

### Pedido

> Planeje uma tarefa: [servico-pedidos] adicionar os novos campos de desconto ao
> PaymentStatusResponseDto e converter para domínio no PaymentStatusMapper.

### Card exibido para validação

```markdown
## [A DEFINIR]. Ajustar mapper do client de status de pagamento (Ana Souza - A fazer)

**Tipo:** feat

**Descrição:** ajustar o processamento das respostas do client **payment-status-client**,
garantindo que os novos campos de desconto retornados pela API de pagamentos sejam convertidos
para o domínio.

**Classes impactadas/criadas:**
- **PaymentStatusResponseDto**
- **PaymentStatusMapper**

**Tarefas:**
- Adicionar os novos campos retornados pela API de pagamentos ao **PaymentStatusResponseDto**.
- Ajustar o **PaymentStatusMapper** para converter os novos atributos para o domínio.
- Criar ou atualizar testes unitários do mapeamento, considerando o contrato da API.

**Critérios de Aceite:**
- O DTO representa os novos campos conforme o contrato da API.
- Os valores recebidos são mapeados para o domínio, incluindo o comportamento para campos ausentes.
- Os testes unitários validam os novos campos e os mapeamentos existentes continuam funcionando.

**Observações:**
- Nomes e tipos dos novos campos [A CONFIRMAR] com o contrato da API de pagamentos.
```

Repare que a skill não inventou os nomes dos campos de desconto: eles não estavam no pedido, então
viraram `[A CONFIRMAR]`.

### Envio ao Confluence

Depois de "Aprovar" e "Exibir e enviar ao Confluence", a conversa segue assim:

```
Chamando mgr-confluence.confluence_get_page: página 123456789
Resposta: "Tarefas do time", versão 41, https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789

Chamando mgr-confluence.confluence_next_task_number: página 123456789
Resposta: números existentes 1 a 11; próximo número 12

A tarefa será gravada como:
  12. Ajustar mapper do client de status de pagamento (Ana Souza - A fazer)
na página "Tarefas do time". Confirma o envio?
```

Você responde "sim". A skill grava:

```
Chamando mgr-confluence.confluence_append_task (tentativa 1 de 4): página 123456789,
título Ajustar mapper do client de status de pagamento, responsável Ana Souza,
status A fazer, conteúdo: card aprovado acima.
Resposta: tarefa 12 registrada, versão 42,
https://suaempresa.atlassian.net/wiki/spaces/ABC/pages/123456789
```

No Confluence, a página ganha ao final um título H2
`12. Ajustar mapper do client de status de pagamento (Ana Souza - A fazer)` seguido do corpo do
card, com negritos, listas, tabelas e código preservados.

## 5.6 Outros exemplos de pedidos

| Pedido | Tipo provável | Observação |
|---|---|---|
| "O endpoint GET /v1/orders retorna 500 quando o cliente não tem pedidos; deveria retornar lista vazia" | fix | O card registra comportamento atual, esperado e reprodução |
| "Extrair a lógica de cálculo de frete do controller para um use case" | refactor | O card preserva comportamento e exige testes de regressão |
| "Adicionar etapa de análise de dependências vulneráveis no pipeline" | ci | O card descreve pipeline afetado, risco e validação |
| "Investigar se vale trocar a fila de reprocessamento por um parking lot" | spike | O card traz pergunta, alternativas, evidências e entregável, sem implementação |
| "Atualizar a versão do framework de testes" | build ou chore | A skill oferece pular a etapa de especificação |

## 5.7 Regras de confirmação

Valem para `confluence_append_task`, `confluence_create_page` e `confluence_update_page`:

- Nada é gravado sem a sua confirmação explícita para aquele conteúdo e aquela página, pedida
  imediatamente antes da gravação.
- Aprovar o conteúdo do card **não** autoriza o envio: a confirmação de envio é separada.
- Respostas ambíguas não contam como confirmação.
- Qualquer mudança depois da confirmação exige nova exibição e nova confirmação.
- Uma confirmação vale para uma única gravação, incluindo as novas tentativas automáticas do mesmo
  conteúdo na mesma página.
- A skill nunca usa `confluence_update_page` para registrar tarefas, porque ela substitui a página
  inteira.

## 5.8 Falhas e novas tentativas

Cada erro vem rotulado pelo servidor:

| Rótulo | Exemplos | O que a skill faz |
|---|---|---|
| `[erro transitorio: pode tentar novamente]` | Timeout, falha de rede, conflito de versão (409), limite de requisições (429), erro 5xx | Até 3 novas tentativas (4 chamadas no total), com o mesmo conteúdo e a mesma página |
| `[erro permanente: nao repetir]` | 400, 401, 403, 404, 413, aprovação de conteúdo exigida, certificado não confiável, URL inválida | Não repete; explica a causa provável e pergunta como seguir |

Antes de cada nova tentativa, a skill verifica se a gravação anterior foi aplicada apesar do erro
(por exemplo, um timeout depois que o Confluence já salvou), procurando a tarefa pelo título. Se ela
já existir, a skill não grava de novo e informa o número e o link.

Exemplo de tentativa com timeout:

```
Chamando mgr-confluence.confluence_append_task (tentativa 1 de 4): ...
Resposta: [erro transitorio: pode tentar novamente] tempo esgotado (ReadTimeout);
a gravacao pode ter sido aplicada

Verificando se a tarefa já foi registrada: confluence_next_task_number, página 123456789
Resposta: números existentes 1 a 11; próximo número 12 (tarefa não encontrada)

Chamando mgr-confluence.confluence_append_task (tentativa 2 de 4): ...
Resposta: tarefa 12 registrada, versão 42, https://...
```

## Próximo passo

[6. Referência das ferramentas MCP](06-ferramentas-mcp.md)
