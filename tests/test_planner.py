from pathlib import Path
from pipeline.planner import compute_batch_size, create_plan, load_plan, save_plan, JobPlan, BatchJob
import tempfile


def test_batch_size_small():
    assert compute_batch_size(50) == 50


def test_batch_size_medium():
    assert compute_batch_size(300) == 50


def test_batch_size_large():
    assert compute_batch_size(1000) == 100


def test_batch_size_very_large():
    assert compute_batch_size(3290) == 200


def test_create_plan_batch_count():
    from pipeline.analyzer import PDFInfo
    info = PDFInfo(path=Path("test.pdf"), page_count=100, file_size_mb=5.0, is_text_based=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        plan = create_plan(info, Path(tmpdir), batch_size=None)
        assert len(plan.batches) == 1


def test_create_plan_ranges():
    from pipeline.analyzer import PDFInfo
    info = PDFInfo(path=Path("test.pdf"), page_count=110, file_size_mb=5.0, is_text_based=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        plan = create_plan(info, Path(tmpdir), batch_size=50)
        assert plan.batches[0].start == 1
        assert plan.batches[0].end == 50
        assert plan.batches[1].start == 51
        assert plan.batches[1].end == 100
        assert plan.batches[2].start == 101
        assert plan.batches[2].end == 110


def test_create_plan_all_pending():
    from pipeline.analyzer import PDFInfo
    info = PDFInfo(path=Path("test.pdf"), page_count=60, file_size_mb=2.0, is_text_based=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        plan = create_plan(info, Path(tmpdir), batch_size=50)
        assert all(b.status == "pending" for b in plan.batches)


def test_save_and_load_plan():
    from pipeline.analyzer import PDFInfo
    info = PDFInfo(path=Path("test.pdf"), page_count=60, file_size_mb=2.0, is_text_based=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        outdir = Path(tmpdir)
        plan = create_plan(info, outdir, batch_size=50)
        save_plan(plan, outdir)
        loaded = load_plan(outdir)
        assert loaded.total_pages == 60
        assert len(loaded.batches) == 2


def test_load_plan_missing_raises():
    with tempfile.TemporaryDirectory() as tmpdir:
        import pytest
        with pytest.raises(FileNotFoundError):
            load_plan(Path(tmpdir))
