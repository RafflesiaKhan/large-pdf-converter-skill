#!/usr/bin/env python3
"""
Usage:
  python convert.py analyze <pdf>
  python convert.py run <pdf> <output_dir> [--batch-size N] [--no-ocr] [--resume]
  python convert.py assemble <output_dir> [--strip-watermarks] [--watermark-pattern PATTERN ...]
  python convert.py full <pdf> <output_dir> [--batch-size N] [--no-ocr] [--strip-watermarks]
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path


def cmd_analyze(args: argparse.Namespace) -> None:
    from pipeline.analyzer import analyze
    info = analyze(Path(args.pdf))
    print(f"Pages       : {info.page_count}")
    print(f"File size   : {info.file_size_mb} MB")
    print(f"Text-based  : {info.is_text_based}")
    print(f"TOC entries : {len(info.bookmarks)}")
    if info.bookmarks:
        for b in info.bookmarks[:10]:
            indent = "  " * (b["level"] - 1)
            print(f"  {indent}[p{b['page']:4d}] {b['title']}")


def cmd_run(args: argparse.Namespace) -> None:
    from pipeline.analyzer import analyze
    from pipeline.planner import create_plan, load_plan, save_plan, STATE_FILE
    from pipeline.converter import run_pending_batches
    from pipeline.extractor import extract_page_images, patch_markdown_images

    pdf = Path(args.pdf)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    images_dir = outdir / "images"
    images_dir.mkdir(exist_ok=True)

    state_path = outdir / STATE_FILE
    if args.resume and state_path.exists():
        print("Resuming existing job...")
        plan = load_plan(outdir)
    else:
        print("Analyzing PDF...")
        info = analyze(pdf)
        print(f"  {info.page_count} pages, {info.file_size_mb} MB, text-based={info.is_text_based}")
        plan = create_plan(info, outdir, batch_size=args.batch_size)
        save_plan(plan, outdir)
        print(f"  Created {len(plan.batches)} batches of ~{plan.batch_size} pages each")

    print(f"\nConverting batches...")
    run_pending_batches(plan, outdir, no_ocr=args.no_ocr)

    print("\nExtracting images and patching markdown...")
    for batch in plan.batches:
        if batch.status != "done":
            continue
        batch_file = outdir / batch.output_file
        markdown = batch_file.read_text(encoding="utf-8")
        if "<!-- image -->" in markdown:
            imgs = extract_page_images(pdf, (batch.start, batch.end), images_dir)
            rel_imgs = [Path("images") / img.name for img in imgs]
            patched = patch_markdown_images(markdown, rel_imgs)
            batch_file.write_text(patched, encoding="utf-8")
            print(f"  batch {batch.id}: replaced {len(imgs)} image(s)")

    print("\nDone. Run 'assemble' to split into section files.")


def cmd_assemble(args: argparse.Namespace) -> None:
    from pipeline.assembler import stitch_batches, split_by_sections, write_sections
    from pipeline.cleaner import strip_watermarks, DEFAULT_WATERMARK_PATTERNS

    outdir = Path(args.output_dir)
    sections_dir = outdir / "sections"

    print("Stitching batches...")
    full_markdown = stitch_batches(outdir)
    print(f"  Total: {len(full_markdown):,} chars, {full_markdown.count(chr(10)):,} lines")

    strip = getattr(args, "strip_watermarks", False)
    custom_patterns = getattr(args, "watermark_pattern", None) or []

    if strip or custom_patterns:
        patterns = custom_patterns if custom_patterns else DEFAULT_WATERMARK_PATTERNS
        before = len(full_markdown)
        full_markdown = strip_watermarks(full_markdown, patterns=patterns)
        removed = before - len(full_markdown)
        print(f"  Watermark stripping: removed {removed:,} characters")

    print("Splitting into sections...")
    sections = split_by_sections(full_markdown)
    print(f"  Found {len(sections)} section(s)")

    write_sections(sections, sections_dir)
    print(f"\nOutput written to: {sections_dir}/")
    print(f"  index.md + {len(sections)} section file(s)")


def cmd_setup(args: argparse.Namespace) -> None:
    import subprocess

    py = sys.version_info
    print(f"Python {py.major}.{py.minor}.{py.micro}")
    if py < (3, 10):
        print("  [FAIL] Python 3.10+ required")
        return

    deps = [("docling", "docling"), ("pypdfium2", "pypdfium2"), ("Pillow", "PIL")]
    missing_pkgs: list[str] = []
    for pkg, import_name in deps:
        try:
            __import__(import_name)
            print(f"  [OK]  {pkg}")
        except ImportError:
            print(f"  [MISSING] {pkg}")
            missing_pkgs.append(pkg)

    if not missing_pkgs:
        print("\nAll dependencies installed. Ready to convert.")
        return

    print(f"\nInstalling: {' '.join(missing_pkgs)}")
    print("Note: docling downloads ~400 MB of model weights on first import (one-time).\n")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet"] + missing_pkgs
    )
    if result.returncode == 0:
        print("\nInstalled. Run setup again to verify, then start your conversion.")
    else:
        print("\nInstall failed. Try manually:")
        print(f"  pip install {' '.join(missing_pkgs)}")


def cmd_full(args: argparse.Namespace) -> None:
    args_run = argparse.Namespace(
        pdf=args.pdf, output_dir=args.output_dir,
        batch_size=args.batch_size, no_ocr=args.no_ocr, resume=False,
    )
    cmd_run(args_run)
    cmd_assemble(argparse.Namespace(
        output_dir=args.output_dir,
        strip_watermarks=getattr(args, "strip_watermarks", False),
        watermark_pattern=getattr(args, "watermark_pattern", None),
    ))


def main() -> int:
    parser = argparse.ArgumentParser(description="Large PDF → Organized Markdown")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Inspect PDF without converting")
    p_analyze.add_argument("pdf")

    p_run = sub.add_parser("run", help="Convert PDF to batch markdown files")
    p_run.add_argument("pdf")
    p_run.add_argument("output_dir")
    p_run.add_argument("--batch-size", type=int, default=None, dest="batch_size")
    p_run.add_argument("--no-ocr", action="store_true", default=True, dest="no_ocr")
    p_run.add_argument("--resume", action="store_true", default=False)

    p_assemble = sub.add_parser("assemble", help="Stitch batches and split into sections")
    p_assemble.add_argument("output_dir")
    p_assemble.add_argument(
        "--strip-watermarks", action="store_true", default=False, dest="strip_watermarks",
        help="Remove common watermark patterns (CONFIDENTIAL, DRAFT, SAMPLE DOCUMENT)"
    )
    p_assemble.add_argument(
        "--watermark-pattern", action="append", dest="watermark_pattern", metavar="PATTERN",
        help="Custom regex pattern to strip (can be used multiple times; implies --strip-watermarks)"
    )

    p_full = sub.add_parser("full", help="analyze + run + assemble in one command")
    p_full.add_argument("pdf")
    p_full.add_argument("output_dir")
    p_full.add_argument("--batch-size", type=int, default=None, dest="batch_size")
    p_full.add_argument("--no-ocr", action="store_true", default=True, dest="no_ocr")
    p_full.add_argument(
        "--strip-watermarks", action="store_true", default=False, dest="strip_watermarks",
        help="Remove common watermark patterns during assemble"
    )
    p_full.add_argument(
        "--watermark-pattern", action="append", dest="watermark_pattern", metavar="PATTERN",
        help="Custom regex pattern to strip (can be used multiple times)"
    )

    sub.add_parser("setup", help="Check Python version and install missing dependencies")

    args = parser.parse_args()
    dispatch = {
        "analyze": cmd_analyze, "run": cmd_run,
        "assemble": cmd_assemble, "full": cmd_full, "setup": cmd_setup,
    }
    dispatch[args.command](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
