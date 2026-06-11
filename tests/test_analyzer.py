from pipeline.analyzer import analyze, PDFInfo
from pathlib import Path


def test_analyze_returns_pdf_info(sample_pdf):
    info = analyze(sample_pdf)
    assert isinstance(info, PDFInfo)


def test_analyze_page_count(sample_pdf):
    info = analyze(sample_pdf)
    assert info.page_count == 3290


def test_analyze_file_size(sample_pdf):
    info = analyze(sample_pdf)
    assert 30 < info.file_size_mb < 40


def test_analyze_detects_text_based(sample_pdf):
    info = analyze(sample_pdf)
    assert info.is_text_based is True


def test_analyze_bookmarks_is_list(sample_pdf):
    info = analyze(sample_pdf)
    assert isinstance(info.bookmarks, list)


def test_analyze_missing_file():
    import pytest
    with pytest.raises(FileNotFoundError):
        analyze(Path("/nonexistent/file.pdf"))
