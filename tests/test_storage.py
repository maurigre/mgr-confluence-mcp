import pytest

from mgr_confluence_mcp.storage import markdown_to_storage, to_storage


def test_should_render_bold_labels_and_lists():
    result = markdown_to_storage("**Objetivo:** algo\n\n- item 1\n- item 2\n")
    assert "<strong>Objetivo:</strong>" in result
    assert "<li>item 1</li>" in result


def test_should_render_tables():
    result = markdown_to_storage("| Campo | Tipo |\n|---|---|\n| id | int |\n")
    assert "<table>" in result
    assert "<td>id</td>" in result


def test_should_escape_raw_html():
    result = markdown_to_storage("<script>alert(1)</script>")
    assert "<script>" not in result
    assert "&lt;script&gt;" in result


def test_should_use_self_closing_tags_for_xhtml():
    result = markdown_to_storage("a  \nb\n\n---\n")
    assert "<br />" in result
    assert "<hr />" in result


def test_should_convert_fenced_code_to_code_macro_with_language():
    result = markdown_to_storage('```json\n{"a": 1}\n```\n')
    assert '<ac:structured-macro ac:name="code">' in result
    assert '<ac:parameter ac:name="language">json</ac:parameter>' in result
    assert '<![CDATA[{"a": 1}\n]]>' in result


def test_should_omit_language_parameter_when_language_is_unsafe():
    result = markdown_to_storage('```js"><x>\ncode\n```\n')
    assert 'ac:name="language"' not in result


def test_should_keep_cdata_valid_when_code_contains_terminator():
    result = markdown_to_storage("```\na ]]> b\n```\n")
    assert "a ]]]]><![CDATA[> b" in result


def test_should_pass_storage_content_unchanged():
    assert to_storage("<p>x</p>", "storage") == "<p>x</p>"


def test_should_reject_unknown_content_format():
    with pytest.raises(ValueError, match="content_format"):
        to_storage("x", "html")
