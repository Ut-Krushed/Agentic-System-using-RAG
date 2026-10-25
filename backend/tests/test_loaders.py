from pathlib import Path
from app.ingestion.loaders import extract_segments

def test_extracts_utf8_text(tmp_path: Path) -> None:
    source = tmp_path / "policy.txt"
    source.write_text("Leave policy\n\nTwenty days.", encoding="utf-8")
    segments = extract_segments(source, ".txt")
    assert segments[0].text == "Leave policy\n\nTwenty days."