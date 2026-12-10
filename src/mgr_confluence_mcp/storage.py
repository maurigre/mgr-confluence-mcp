"""Conversao de Markdown para o formato storage (XHTML) do Confluence.

HTML bruto no Markdown e escapado (html=False) para evitar injecao de marcacao.
Blocos de codigo viram a macro 'code' do Confluence.
"""

from __future__ import annotations

import re
from typing import Any

from markdown_it import MarkdownIt

_LANGUAGE_PATTERN = re.compile(r"^[A-Za-z0-9#+-]{1,30}$")


def _cdata(text: str) -> str:
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def _code_macro(code: str, language: str) -> str:
    language_parameter = ""
    if _LANGUAGE_PATTERN.match(language):
        language_parameter = f'<ac:parameter ac:name="language">{language.lower()}</ac:parameter>'
    return (
        '<ac:structured-macro ac:name="code">'
        f"{language_parameter}"
        f"<ac:plain-text-body>{_cdata(code)}</ac:plain-text-body>"
        "</ac:structured-macro>\n"
    )


def _render_fence(_renderer: Any, tokens: list, idx: int, _options: Any, _env: Any) -> str:
    token = tokens[idx]
    language = token.info.strip().split(maxsplit=1)[0] if token.info.strip() else ""
    return _code_macro(token.content, language)


def _render_code_block(_renderer: Any, tokens: list, idx: int, _options: Any, _env: Any) -> str:
    return _code_macro(tokens[idx].content, "")


def _build_parser() -> MarkdownIt:
    parser = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    parser.add_render_rule("fence", _render_fence)
    parser.add_render_rule("code_block", _render_code_block)
    return parser


_PARSER = _build_parser()


def markdown_to_storage(markdown: str) -> str:
    """Converte Markdown (CommonMark + tabelas) em XHTML do formato storage."""
    return _PARSER.render(markdown)


def to_storage(content: str, content_format: str) -> str:
    """Normaliza o conteudo recebido pelas ferramentas para o formato storage."""
    if content_format == "markdown":
        return markdown_to_storage(content)
    if content_format == "storage":
        return content
    raise ValueError("content_format deve ser 'markdown' ou 'storage'")
