"""
Chunking strategy: split cleaned text into overlapping word-count windows.
Configurable size/overlap per FR-3.
"""

DEFAULT_CHUNK_SIZE = 220   # words
DEFAULT_OVERLAP = 40       # words


def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    step = chunk_size - overlap
    while start < len(words):
        window = words[start:start + chunk_size]
        chunks.append(" ".join(window))
        if start + chunk_size >= len(words):
            break
        start += step
    return chunks
