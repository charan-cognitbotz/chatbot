from app.services.chunking import chunk_pages

def test_chunking_preserves_pages():
    chunks = chunk_pages([(3, "alpha " * 30)], 40, 5, "doc")
    assert chunks and all(c.page_number == 3 for c in chunks)
