import tempfile
from pathlib import Path
from pipeline.assembler import stitch_batches, split_by_sections, write_index, write_sections


def test_stitch_batches_order():
    with tempfile.TemporaryDirectory() as tmpdir:
        d = Path(tmpdir)
        (d / "batch_002.md").write_text("second")
        (d / "batch_001.md").write_text("first")
        (d / "batch_003.md").write_text("third")
        result = stitch_batches(d)
        assert result.index("first") < result.index("second") < result.index("third")


def test_split_by_sections_single_heading():
    md = "# Introduction\n\nSome content here.\n"
    sections = split_by_sections(md)
    assert len(sections) == 1
    assert "01_introduction.md" in sections


def test_split_by_sections_multiple_headings():
    md = "# Alpha\n\ncontent a\n\n# Beta\n\ncontent b\n\n# Gamma\n\ncontent c"
    sections = split_by_sections(md)
    assert len(sections) == 3
    assert "01_alpha.md" in sections
    assert "02_beta.md" in sections
    assert "03_gamma.md" in sections


def test_split_by_sections_heading_content():
    md = "# My Section\n\nThis is the body."
    sections = split_by_sections(md)
    content = sections["01_my_section.md"]
    assert "# My Section" in content
    assert "This is the body." in content


def test_split_by_sections_no_headings_returns_single():
    md = "Just some text without any headings."
    sections = split_by_sections(md)
    assert len(sections) == 1
    assert "document.md" in sections


def test_write_index_contains_links():
    sections = {"01_intro.md": "# Intro\n\nText", "02_body.md": "# Body\n\nText"}
    index = write_index(sections)
    assert "(01_intro.md)" in index
    assert "(02_body.md)" in index
    assert "[Intro]" in index
    assert "[Body]" in index


def test_write_sections_creates_files():
    with tempfile.TemporaryDirectory() as tmpdir:
        d = Path(tmpdir)
        sections = {"01_intro.md": "# Intro\n\nHello", "02_body.md": "# Body\n\nWorld"}
        write_sections(sections, d)
        assert (d / "01_intro.md").read_text() == "# Intro\n\nHello"
        assert (d / "02_body.md").read_text() == "# Body\n\nWorld"
