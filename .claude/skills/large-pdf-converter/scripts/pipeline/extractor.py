from __future__ import annotations
import re
from pathlib import Path

import pypdfium2 as pdfium


def extract_page_images(
    pdf_path: Path,
    page_range: tuple[int, int],
    output_dir: Path,
) -> list[Path]:
    """Extract embedded image objects from pages in page_range (1-based, inclusive)."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = pdfium.PdfDocument(str(pdf_path))
    start, end = page_range
    saved: list[Path] = []

    for page_no in range(start, end + 1):
        page = doc[page_no - 1]
        for idx, obj in enumerate(page.get_objects()):
            if not isinstance(obj, pdfium.PdfImage):
                continue
            try:
                bitmap = obj.get_bitmap()
                pil_img = bitmap.to_pil()
                img_path = output_dir / f"p{page_no:04d}_{idx:02d}.png"
                pil_img.save(str(img_path))
                saved.append(img_path)
            except Exception:
                pass

    return saved


def patch_markdown_images(markdown: str, image_paths: list[Path]) -> str:
    """Replace <!-- image --> placeholders with actual image references in order."""
    image_iter = iter(image_paths)
    result_parts: list[str] = []
    last_end = 0

    for match in re.finditer(r"<!-- image -->", markdown):
        result_parts.append(markdown[last_end:match.start()])
        try:
            img_path = next(image_iter)
            result_parts.append(f"![]({img_path})")
        except StopIteration:
            result_parts.append("<!-- image -->")
        last_end = match.end()

    result_parts.append(markdown[last_end:])
    return "".join(result_parts)
