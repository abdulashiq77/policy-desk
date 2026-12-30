"""Split policy markdown into heading-scoped, word-bounded chunks with overlap."""


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split markdown at '##' headings, keeping only sections with non-empty text."""
    sections: list[tuple[str, str]] = []
    heading = "General"
    lines: list[str] = []
    for raw in markdown.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            body = "\n".join(lines).strip()
            if body:
                sections.append((heading, body))
            heading = line[3:].strip() or "General"
            lines = []
        elif line.startswith("# ") and not lines and not sections:
            # Skip a single top-level document title line before the first '##' section.
            continue
        else:
            lines.append(raw)
    body = "\n".join(lines).strip()
    if body:
        sections.append((heading, body))
    return sections


def split_words(text: str, max_words: int = 120, overlap: int = 20) -> list[str]:
    """Cut long text into word windows that share `overlap` words at boundaries."""
    if max_words <= 0 or overlap < 0 or overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    words = text.split()
    pieces: list[str] = []
    start = 0
    while start < len(words):
        pieces.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
        start += max_words - overlap
    return pieces


def chunk_document(markdown: str, max_words: int = 120) -> list[tuple[str, str]]:
    """Return [(section_heading, chunk_text), ...] for a markdown policy document."""
    overlap = min(20, max(0, max_words - 1))
    chunks: list[tuple[str, str]] = []
    for section, body in split_sections(markdown):
        for piece in split_words(body, max_words=max_words, overlap=overlap):
            chunks.append((section, piece))
    return chunks
