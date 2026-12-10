import pytest

from mgr_confluence_mcp.tasks import append_task, next_task_number, task_heading, task_numbers


def test_should_return_one_when_page_is_empty():
    assert next_task_number("") == 1


def test_should_return_one_when_page_has_no_numbered_h2():
    assert next_task_number("<h2>Visão geral</h2><h2>Nova seção</h2>") == 1


def test_should_return_highest_number_plus_one_even_out_of_order():
    storage = "<h2>1. A (X - Entregue)</h2><h2>8. B (X - Entregue)</h2><h2>3. C</h2>"
    assert next_task_number(storage) == 9


def test_should_ignore_numbers_outside_h2():
    storage = "<h1>50. Titulo</h1><h3>40. Sub</h3><p>30. texto</p><h2>2. Task</h2>"
    assert task_numbers(storage) == [2]


def test_should_read_numbers_from_h2_with_attributes_inner_tags_and_entities():
    storage = (
        '<h2 id="x"><strong>4.</strong>&nbsp;Listar</h2><H2>\n 5) Outro\n</H2><h2>6 - Terceiro</h2>'
    )
    assert task_numbers(storage) == [4, 5, 6]


def test_should_build_heading_with_responsible_and_status():
    assert task_heading(3, "  Listar   pedidos ", "Ana", "Entregue") == (
        "3. Listar pedidos (Ana - Entregue)"
    )


def test_should_build_heading_with_defaults_when_responsible_and_status_are_missing():
    assert task_heading(1, "Titulo", None, "  ") == "1. Titulo (A definir - A fazer)"


def test_should_reject_empty_title():
    with pytest.raises(ValueError, match="titulo"):
        task_heading(1, "   ", None, None)


def test_should_append_escaped_heading_and_body_at_the_end():
    result = append_task("<p>antes</p>", "2. A & <B> (X - Y)", "<p>corpo</p>")
    assert result == "<p>antes</p><h2>2. A &amp; &lt;B&gt; (X - Y)</h2><p>corpo</p>"
