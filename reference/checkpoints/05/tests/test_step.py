from checkpoint import index_page

def test_html() -> None:
    page = index_page()
    assert "<!doctype html>" in page
    assert "<h1>Todos</h1>" in page
