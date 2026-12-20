from dataclasses import dataclass
import re

@dataclass
class TextChunk:
    chunk_id: str
    text: str
    page_number: int

def chunk_pages(pages: list[tuple[int, str]], size: int, overlap: int, document_id: str):
    out = []
    for page, text in pages:
        text = re.sub(r"\s+", " ", text).strip()
        if not text: continue
        start = 0
        while start < len(text):
            end = min(len(text), start + size)
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                end = boundary if boundary > start + size // 2 else end
            out.append(TextChunk(f"{document_id}-{page}-{len(out)}", text[start:end].strip(), page))
            if end >= len(text): break
            start = max(0, end - overlap)
    return out
