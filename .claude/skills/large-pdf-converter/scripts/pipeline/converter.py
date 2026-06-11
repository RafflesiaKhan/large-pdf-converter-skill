from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path

from pipeline.planner import BatchJob, JobPlan, save_plan


def convert_batch(pdf_path: Path, batch: BatchJob, output_dir: Path, no_ocr: bool = True) -> str:
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = not no_ocr

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    result = converter.convert(
        str(pdf_path),
        page_range=(batch.start, batch.end),
    )
    markdown = result.document.export_to_markdown()

    out_path = Path(output_dir) / batch.output_file
    out_path.write_text(markdown, encoding="utf-8")
    return markdown


def run_pending_batches(plan: JobPlan, output_dir: Path, no_ocr: bool = True) -> None:
    pdf_path = Path(plan.pdf_path)
    output_dir = Path(output_dir)
    total = len(plan.batches)

    for i, batch in enumerate(plan.batches, 1):
        if batch.status == "done":
            print(f"  [{i}/{total}] batch {batch.id} already done — skipping")
            continue

        print(f"  [{i}/{total}] Converting pages {batch.start}–{batch.end}...")
        try:
            convert_batch(pdf_path, batch, output_dir, no_ocr=no_ocr)
            batch.status = "done"
        except Exception as exc:
            batch.status = "failed"
            print(f"  !! batch {batch.id} FAILED: {exc}")

        plan.updated_at = datetime.now(timezone.utc).isoformat()
        save_plan(plan, output_dir)

    failed = [b for b in plan.batches if b.status == "failed"]
    if failed:
        print(f"\nWARNING: {len(failed)} batch(es) failed: {[b.id for b in failed]}")
