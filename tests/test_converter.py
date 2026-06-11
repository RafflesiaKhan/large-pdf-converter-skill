import tempfile
from pathlib import Path
from pipeline.analyzer import analyze
from pipeline.planner import create_plan, load_plan, save_plan, BatchJob
from pipeline.converter import convert_batch, run_pending_batches


def test_convert_batch_returns_markdown(sample_pdf, tmp_path):
    batch = BatchJob(id="001", start=1, end=3, status="pending", output_file="batch_001.md")
    md = convert_batch(sample_pdf, batch, tmp_path, no_ocr=True)
    assert isinstance(md, str)
    assert len(md) > 100
    assert "NovaBank" in md


def test_convert_batch_writes_file(sample_pdf, tmp_path):
    batch = BatchJob(id="001", start=1, end=3, status="pending", output_file="batch_001.md")
    convert_batch(sample_pdf, batch, tmp_path, no_ocr=True)
    assert (tmp_path / "batch_001.md").exists()


def test_run_pending_skips_done(sample_pdf, tmp_path):
    info = analyze(sample_pdf)
    plan = create_plan(info, tmp_path, batch_size=info.page_count)
    plan.batches[0].status = "done"
    save_plan(plan, tmp_path)
    run_pending_batches(plan, tmp_path, no_ocr=True)
    assert not (tmp_path / "batch_001.md").exists()


def test_run_pending_marks_batch_done(sample_pdf, tmp_path):
    info = analyze(sample_pdf)
    plan = create_plan(info, tmp_path, batch_size=2)
    first_batch = plan.batches[0]
    convert_batch(sample_pdf, first_batch, tmp_path, no_ocr=True)
    first_batch.status = "done"
    save_plan(plan, tmp_path)
    loaded = load_plan(tmp_path)
    assert loaded.batches[0].status == "done"
