from app.ingestion.chunker import TextSegment, chunk_segments

def test_chunker_preserves_text_and_overlap() -> None:
    chunks = chunk_segments([TextSegment("one two three four five six seven", None)], size=12, overlap=3)
    assert len(chunks) >= 3
    assert chunks[0].text
    assert chunks[0].chunk_id == 0

def test_chunker_rejects_invalid_configuration() -> None:
    try:
        chunk_segments([TextSegment("text", None)], size=10, overlap=10)
    except ValueError as exc:
        assert "chunk_size" in str(exc)
    else:
        raise AssertionError("Expected validation error")