# 2. Instalação

## Requisitos

| Requisito | Versão | Para quê | Como verificar |
|---|---|---|---|
| Python | 3.12 ou superior | Executar o servidor e a CLI | `python3 --version` |
| make | qualquer | Atalhos do projeto | `make --version` |
| Conta Atlassian | com acesso ao Confluence Cloud | Autenticar na API | Acessar o Confluence no navegador |
| Node.js | 22.23.4 ou superior | Somente para `make inspect` (opcional) | `node --version` |
| uv | qualquer | Somente para distribuição via git ou registro ([capítulo 10](10-distribuicao.md)) | `uv --version` |

O Inspector funciona com versões de Node um pouco anteriores, mas o npm exibe um aviso
`EBADENGINE`. Esse aviso não impede a execução.

## Instalar

Na pasta do projeto:

```bash
make install
```

O que acontece:

1. Cria o ambiente virtual `.venv` com o `python3` do sistema e atualiza o `pip` dentro dele.
2. Instala o projeto em modo editável (`pip install -e '.[dev]'`), com as dependências de
   desenvolvimento (pytest, ruff, pip-audit).
3. Cria os executáveis `.venv/bin/mgr-confluence-mcp` (servidor) e `.venv/bin/mgr-confluence` (CLI).

Para usar outro Python, informe o caminho: `make install PYTHON=/caminho/python3.13`.

## Verificar

```bash
make test
```

Resultado esperado: todos os testes passam, por exemplo `90 passed`. Os testes não acessam o
Confluence real; um deles inicia o servidor de verdade via stdio para validar que ele sobe e lista
as ferramentas.

Para conferir os executáveis:

```bash
.venv/bin/mgr-confluence --help
.venv/bin/mgr-confluence-mcp --help
```

## Atualizar

Como a instalação é editável, alterações no código valem na próxima vez que o servidor iniciar
(reinicie o agente ou o Inspector). Depois de mudar dependências no `pyproject.toml`, rode
`make install` de novo.

A skill é copiada para os repositórios no `make init`. Se o `SKILL.md` deste projeto mudar, rode o
`init` de novo com `FORCE=1` nos repositórios onde ela foi instalada (ver
[capítulo 4](04-configurar-repositorio.md#47-atualizar-a-configuração)).

## Desinstalar

1. Remova a configuração dos repositórios onde rodou o `init` (arquivos listados no
   [capítulo 4](04-configurar-repositorio.md#43-arquivos-gerados)).
2. Apague as credenciais: `rm ~/.config/mgr-confluence/credentials`.
3. Revogue o API token em https://id.atlassian.com/manage-profile/security/api-tokens.
4. Apague o ambiente virtual: `rm -rf .venv`.

## Próximo passo

[3. Credenciais e certificados](03-credenciais.md)
