from pathlib import Path
from pipeline.extractor import extract_page_images, patch_markdown_images


def test_extract_finds_image_on_page_4(sample_pdf, tmp_path):
    images = extract_page_images(sample_pdf, page_range=(4, 4), output_dir=tmp_path)
    assert len(images) >= 1
    assert images[0].exists()
    assert images[0].suffix == ".png"


def test_extract_returns_list_for_text_only_page(sample_pdf, tmp_path):
    images = extract_page_images(sample_pdf, page_range=(1, 1), output_dir=tmp_path)
    assert isinstance(images, list)


def test_extract_image_naming(sample_pdf, tmp_path):
    images = extract_page_images(sample_pdf, page_range=(4, 4), output_dir=tmp_path)
    assert any("p0004" in img.name for img in images)


def test_patch_replaces_placeholder():
    markdown = "Some text\n\n<!-- image -->\n\nMore text\n\n<!-- image -->"
    image_paths = [Path("images/p0004_00.png"), Path("images/p0005_00.png")]
    result = patch_markdown_images(markdown, image_paths)
    assert "<!-- image -->" not in result
    assert "![](images/p0004_00.png)" in result
    assert "![](images/p0005_00.png)" in result


def test_patch_with_fewer_images_than_placeholders():
    markdown = "<!-- image -->\n<!-- image -->\n<!-- image -->"
    image_paths = [Path("images/p0001_00.png")]
    result = patch_markdown_images(markdown, image_paths)
    assert "![](images/p0001_00.png)" in result
    assert result.count("<!-- image -->") == 2
