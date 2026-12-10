"""Regras de numeracao e montagem de tarefas em uma pagina unica do Confluence.

Cada tarefa e um titulo H2 no formato 'N. Titulo (Responsavel - Status)'.
O proximo numero e o maior N existente + 1; H2 sem numero sao ignorados.
"""

from __future__ import annotations

import html
import re

_H2_PATTERN = re.compile(r"<h2\b[^>]*>(.*?)</h2>", re.IGNORECASE | re.DOTALL)
_TAG_PATTERN = re.compile(r"<[^>]+>")
_NUMBER_PATTERN = re.compile(r"^\s*(\d+)\s*[.)\-]")

DEFAULT_RESPONSIBLE = "A definir"
DEFAULT_STATUS = "A fazer"


def _heading_text(raw: str) -> str:
    text = html.unescape(_TAG_PATTERN.sub("", raw))
    return text.replace(" ", " ").strip()


def task_numbers(storage: str) -> list[int]:
    """Numeros de tarefa encontrados nos H2 da pagina, na ordem do documento."""
    numbers = []
    for raw in _H2_PATTERN.findall(storage):
        match = _NUMBER_PATTERN.match(_heading_text(raw))
        if match:
            numbers.append(int(match.group(1)))
    return numbers


def next_task_number(storage: str) -> int:
    """Maior numero de tarefa existente + 1 (1 para pagina sem tarefas)."""
    return max(task_numbers(storage), default=0) + 1


def task_heading(number: int, title: str, responsible: str | None, status: str | None) -> str:
    """Texto do titulo da tarefa, sem marcacao."""
    clean_title = " ".join(title.split())
    if not clean_title:
        raise ValueError("O titulo da tarefa nao pode ser vazio")
    owner = (responsible or "").strip() or DEFAULT_RESPONSIBLE
    state = (status or "").strip() or DEFAULT_STATUS
    return f"{number}. {clean_title} ({owner} - {state})"


def append_task(storage: str, heading: str, body_storage: str) -> str:
    """Acrescenta a tarefa (H2 + corpo) ao final do conteudo existente."""
    return f"{storage}<h2>{html.escape(heading, quote=False)}</h2>{body_storage}"
