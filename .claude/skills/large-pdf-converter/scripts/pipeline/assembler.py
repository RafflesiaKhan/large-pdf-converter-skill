from __future__ import annotations
import re
from pathlib import Path


def stitch_batches(output_dir: Path) -> str:
    """Concatenate all batch_NNN.md files in numeric order."""
    batch_files = sorted(Path(output_dir).glob("batch_*.md"))
    return "\n\n".join(f.read_text(encoding="utf-8") for f in batch_files)


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "_", text)
    return text[:60].strip("_")


def _find_top_level_heading_pattern(markdown: str) -> re.Pattern | None:
    """Return a compiled regex for the shallowest heading level present in the document."""
    for hashes in ("# ", "## ", "### "):
        # Match lines that start with exactly this heading level (not deeper)
        escaped = re.escape(hashes)
        pattern = re.compile(rf"^({escaped}.+)$", re.MULTILINE)
        if pattern.search(markdown):
            return pattern
    return None


def split_by_sections(markdown: str) -> dict[str, str]:
    """Split markdown at the shallowest heading level present.

    Returns {filename: content}. Falls back to {"document.md": markdown} if no headings.
    """
    pattern = _find_top_level_heading_pattern(markdown)
    if pattern is None:
        return {"document.md": markdown}

    matches = list(pattern.finditer(markdown))
    if not matches:
        return {"document.md": markdown}

    sections: dict[str, str] = {}
    for i, match in enumerate(matches):
        raw_heading = match.group(1)
        heading_text = raw_heading.lstrip("# ").strip()
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        content = markdown[start:end].strip()
        filename = f"{i + 1:02d}_{_slugify(heading_text)}.md"
        sections[filename] = content

    return sections


def write_index(sections: dict[str, str]) -> str:
    lines = ["# Document Index\n"]
    for filename, content in sections.items():
        first_line = content.split("\n")[0].lstrip("# ").strip()
        lines.append(f"- [{first_line}]({filename})")
    return "\n".join(lines)


def _fix_image_paths(content: str) -> str:
    """Rewrite image paths from images/ to ../images/ for files living in sections/."""
    return re.sub(r"!\[\]\(images/", "![](../images/", content)


def write_sections(sections: dict[str, str], output_dir: Path) -> None:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in sections.items():
        (output_dir / filename).write_text(_fix_image_paths(content), encoding="utf-8")
    index = write_index(sections)
    (output_dir / "index.md").write_text(index, encoding="utf-8")
