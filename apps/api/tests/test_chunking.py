from app.services.chunking import chunk_text

def test_chunk_text_returns_chunks():
    text = "A" * 2000
    chunks = chunk_text(text, chunk_size=500, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) > 0 for c in chunks)
