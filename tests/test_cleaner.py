from pipeline.cleaner import strip_watermarks, DEFAULT_WATERMARK_PATTERNS


def test_strips_exact_watermark():
    text = "Some content.\n\nSAMPLE DOCUMENT CONFIDENTIAL - DRAFT\n\nMore content."
    result = strip_watermarks(text)
    assert "SAMPLE DOCUMENT CONFIDENTIAL - DRAFT" not in result
    assert "Some content." in result
    assert "More content." in result


def test_strips_with_extra_spaces():
    # Docling often inserts extra spaces between watermark words
    text = "End of section. SAMPLE  DOCUMENT CONFIDENTIAL  -  DRAFT"
    result = strip_watermarks(text)
    assert "SAMPLE" not in result
    assert "End of section." in result


def test_strips_inline_within_paragraph():
    text = "Approvals SAMPLE  DOCUMENT CONFIDENTIAL  -  DRAFT\n\nNext para."
    result = strip_watermarks(text)
    assert "SAMPLE" not in result
    assert "Approvals" in result
    assert "Next para." in result


def test_strips_standalone_sample_document():
    text = "Title page\n\nSAMPLE  DOCUMENT\n\nBody text."
    result = strip_watermarks(text)
    assert "SAMPLE  DOCUMENT" not in result
    assert "Body text." in result


def test_strips_confidential_draft():
    text = "Footer: CONFIDENTIAL - DRAFT"
    result = strip_watermarks(text)
    assert "CONFIDENTIAL - DRAFT" not in result


def test_collapses_multiple_blank_lines():
    text = "Para one.\n\n\n\n\n\nPara two."
    result = strip_watermarks(text)
    assert "\n\n\n" not in result


def test_custom_patterns():
    text = "PUBLIC DRAFT FOR REVIEW\n\nContent here."
    result = strip_watermarks(text, patterns=[r"PUBLIC DRAFT FOR REVIEW"])
    assert "PUBLIC DRAFT FOR REVIEW" not in result
    assert "Content here." in result


def test_no_false_positives():
    text = "The document is confidential and still a draft."
    result = strip_watermarks(text)
    # Lowercase "confidential" and "draft" within sentences should not be touched
    assert result == text


def test_empty_string():
    assert strip_watermarks("") == ""
