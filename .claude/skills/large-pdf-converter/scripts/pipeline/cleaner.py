from __future__ import annotations
import re

# Watermark text Docling commonly extracts from stamped PDFs.
# Patterns are case-sensitive uppercase to avoid false positives on normal prose.
# \s+ handles extra spaces Docling inserts between watermark words.
DEFAULT_WATERMARK_PATTERNS: list[str] = [
    r"SAMPLE\s+DOCUMENT\s+CONFIDENTIAL\s*[-–]\s*DRAFT",
    r"SAMPLE\s+DOCUMENT",
    r"CONFIDENTIAL\s*[-–]\s*DRAFT",
]


def strip_watermarks(text: str, patterns: list[str] | None = None) -> str:
    """Remove watermark strings from markdown text and clean up resulting blank lines.

    Uses DEFAULT_WATERMARK_PATTERNS unless a custom list is provided.
    Patterns are matched as plain substrings with flexible whitespace (regex).
    """
    if not text:
        return text

    active = patterns if patterns is not None else DEFAULT_WATERMARK_PATTERNS
    for pattern in active:
        text = re.sub(pattern, "", text)

    # Collapse runs of 3+ newlines down to 2 (one blank line between paragraphs)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove lines that became nothing but whitespace after stripping
    lines = text.split("\n")
    cleaned: list[str] = []
    prev_blank = False
    for line in lines:
        is_blank = not line.strip()
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank

    return "\n".join(cleaned)
