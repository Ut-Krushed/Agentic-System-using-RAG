from pathlib import Path
from app.ingestion.chunker import TextSegment, clean_text

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown"}
class ExtractionError(ValueError): pass

def extract_segments(path: Path, suffix: str) -> list[TextSegment]:
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ExtractionError("Unsupported document type.")
    if suffix == ".pdf":
        try:
            import fitz
            pdf = fitz.open(path)
            segments = [TextSegment(clean_text(page.get_text("text")), page.number + 1) for page in pdf]
            pdf.close()
        except ImportError as exc:
            raise ExtractionError("PDF support is not installed.") from exc
        except Exception as exc:
            raise ExtractionError("Unable to extract readable text from this PDF.") from exc
    else:
        try: segments = [TextSegment(clean_text(path.read_text(encoding="utf-8")), None)]
        except UnicodeDecodeError as exc: raise ExtractionError("Text documents must be UTF-8 encoded.") from exc
    segments = [segment for segment in segments if segment.text]
    if not segments: raise ExtractionError("The document contains no extractable text.")
    return segments