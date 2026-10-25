from dataclasses import dataclass
import re

@dataclass(frozen=True)
class TextSegment:
    text: str
    page_number: int | None

@dataclass(frozen=True)
class Chunk:
    text: str
    chunk_id: int
    page_number: int | None

def clean_text(text: str) -> str:
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()

def chunk_segments(segments: list[TextSegment], size: int, overlap: int) -> list[Chunk]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("chunk_size must be positive and greater than chunk_overlap")
    chunks: list[Chunk] = []
    for segment in segments:
        text = clean_text(segment.text)
        start = 0
        while start < len(text):
            end = min(len(text), start + size)
            if end < len(text):
                boundary = max(text.rfind("\n", start, end), text.rfind(". ", start, end), text.rfind(" ", start, end))
                if boundary > start + (size // 2):
                    end = boundary + 1
            value = text[start:end].strip()
            if value:
                chunks.append(Chunk(text=value, chunk_id=len(chunks), page_number=segment.page_number))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks