from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import pypdfium2 as pdfium


@dataclass
class PDFInfo:
    path: Path
    page_count: int
    file_size_mb: float
    is_text_based: bool
    bookmarks: list[dict] = field(default_factory=list)


def analyze(pdf_path: Path) -> PDFInfo:
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc = pdfium.PdfDocument(str(pdf_path))
    page_count = len(doc)
    file_size_mb = round(pdf_path.stat().st_size / (1024 * 1024), 2)

    sample_n = min(5, page_count)
    total_chars = sum(
        doc[i].get_textpage().count_chars() for i in range(sample_n)
    )
    is_text_based = (total_chars / sample_n) > 100

    bookmarks: list[dict] = []
    try:
        for item in doc.get_toc():
            bookmarks.append({
                "title": item.title,
                "page": item.page_index + 1,
                "level": item.level,
            })
    except Exception:
        pass

    return PDFInfo(
        path=pdf_path,
        page_count=page_count,
        file_size_mb=file_size_mb,
        is_text_based=is_text_based,
        bookmarks=bookmarks,
    )
