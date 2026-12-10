VENV        ?= .venv
PYTHON      ?= python3
BIN         := $(VENV)/bin
INSPECTOR   := @modelcontextprotocol/inspector@2.18.0

TARGET      ?= $(CURDIR)
CLIENTS     ?= claude,codex,antigravity,copilot
BASE_URL    ?=
EMAIL       ?=
PAGE_ID     ?=
RESPONSIBLE ?=

.DEFAULT_GOAL := help
.PHONY: help install test test-one lint format audit check run inspect credentials init build clean

help: ## Lista os alvos disponiveis
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-12s %s\n", $$1, $$2}'

$(BIN)/python:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --quiet --disable-pip-version-check -U pip

install: $(BIN)/python ## Cria o venv e instala o projeto com dependencias de desenvolvimento
	$(BIN)/pip install --quiet --disable-pip-version-check -e '.[dev]'

test: ## Roda todos os testes
	$(BIN)/pytest -q

test-one: ## Roda testes filtrados: make test-one K=append
	$(BIN)/pytest -q -k "$(K)"

lint: ## Verifica lint e formatacao (ruff)
	$(BIN)/ruff check src tests
	$(BIN)/ruff format --check src tests

format: ## Formata o codigo e aplica correcoes seguras de lint
	$(BIN)/ruff format src tests
	$(BIN)/ruff check --fix src tests

audit: ## Procura vulnerabilidades conhecidas nas dependencias
	$(BIN)/pip-audit --skip-editable

check: lint test audit ## Lint, testes e auditoria

run: ## Inicia o servidor MCP via stdio (Ctrl+C para sair)
	$(BIN)/mgr-confluence-mcp $(if $(BASE_URL),--base-url $(BASE_URL))

inspect: ## Abre o MCP Inspector conectado ao servidor (requer Node)
	npx -y $(INSPECTOR) $(abspath $(BIN))/mgr-confluence-mcp $(if $(BASE_URL),--base-url $(BASE_URL))

credentials: ## Grava credenciais (opcional BASE_URL=... EMAIL=...; token sempre pedido oculto)
	$(BIN)/mgr-confluence credentials $(if $(BASE_URL),--base-url "$(BASE_URL)") $(if $(EMAIL),--email "$(EMAIL)")

init: ## Configura um repo: make init TARGET=/repo BASE_URL=https://x.atlassian.net PAGE_ID=123
	@test -n "$(BASE_URL)" || { echo "Informe BASE_URL=https://<empresa>.atlassian.net"; exit 2; }
	$(BIN)/mgr-confluence init --target "$(TARGET)" --clients "$(CLIENTS)" --base-url "$(BASE_URL)" \
		$(if $(PAGE_ID),--page-id "$(PAGE_ID)") $(if $(RESPONSIBLE),--responsible "$(RESPONSIBLE)") \
		$(if $(FORCE),--force)

build: ## Gera o wheel em dist/
	$(BIN)/pip wheel --quiet --no-deps --disable-pip-version-check -w dist .

clean: ## Remove artefatos de build e caches (mantem o venv)
	rm -rf dist build .pytest_cache .ruff_cache
	find src tests -type d -name __pycache__ -prune -exec rm -rf {} +
