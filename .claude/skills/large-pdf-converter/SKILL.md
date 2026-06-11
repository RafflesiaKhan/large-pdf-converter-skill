---
name: large-pdf-converter
description: Convert a large PDF (any number of pages) into organized per-section Markdown files with real images extracted and linked. Handles batching, crash recovery, and section splitting automatically. Use when asked to "convert PDF to markdown", "process a large PDF", "extract markdown from PDF", or "convert <file>.pdf to markdown".
---

# Large PDF Converter

You convert large PDFs to organized Markdown using the pipeline scripts in `.claude/skills/large-pdf-converter/scripts/`.

**Scripts location:** `.claude/skills/large-pdf-converter/scripts/convert.py`

**Python:** Use `.venv/bin/python` if it exists in the project root, otherwise `python3`.

**IMPORTANT: Every step in this skill requires running a Bash command. You must execute the commands — never estimate, guess, or reason from memory. If a command fails, report the error. Do not substitute your own knowledge for script output.**

---

## Step 0: Verify the environment

**Run this first — before anything else.** It checks Python version and installs missing packages automatically.

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py setup
```

Expected output when ready:
```
Python 3.x.x
  [OK]  docling
  [OK]  pypdfium2
  [OK]  Pillow

All dependencies installed. Ready to convert.
```

If any package shows `[MISSING]`, the command installs it and prints next steps. Run `setup` again to confirm before proceeding.

If `python` is not found, tell the user:
> "Python 3.10+ is required but wasn't found. Please install it from python.org, then re-run setup."

> **Note on first run:** `docling` downloads ~400 MB of ML model weights on first import. This is one-time and cached locally — subsequent runs are fast.

---

## Step 1: Collect inputs

Ask if not provided:

> "What's the path to the PDF you want to convert, and where should I save the output?"

Collect:
- `PDF_PATH` — path to the PDF file
- `OUTPUT_DIR` — where to save the results (will be created if it doesn't exist)

---

## Step 2: Analyze the PDF

**You MUST run this command. Do not estimate page count, file size, or conversion time from memory.**

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py analyze <PDF_PATH>
```

This command is fast (< 2 seconds) and read-only. Run it immediately without asking.

The output will look like:
```
Pages       : 3290
File size   : 33.2 MB
Text-based  : True
TOC entries : 0
```

Read the actual output and tell the user:
- Exact page count and file size (from script output, not guessed)
- Text-based (`True`) → use `--no-ocr`, estimated time: `pages × 2s`
- Text-based (`False`) → OCR needed, estimated time: `pages × 30s`
- TOC entries present → sections will split cleanly on bookmarks
- TOC entries = 0 → sections will split on headings found in content

**Example announcement after running analyze:**
> "The PDF has 3290 pages (33.2 MB), text-based, no TOC. Estimated conversion time: ~1.8 hours with batch size 100. Want me to test on the first 20 pages first, or start the full run?"

---

## Step 3: Run the conversion

Choose flags based on Step 2 script output:

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py run \
  <PDF_PATH> <OUTPUT_DIR> \
  [--batch-size N] [--no-ocr] [--resume]
```

**Batch size — pick based on page count from Step 2:**

| Pages | `--batch-size` |
|-------|---------------|
| < 100 | omit (auto) |
| 100–1000 | `50` |
| 1000–5000 | `100` |
| 5000+ | `200` |

- `Text-based: True` → always add `--no-ocr` (15× faster, no quality loss)
- `Text-based: False` → omit `--no-ocr` (OCR required)
- Resuming an interrupted run → add `--resume`

**Always confirm before starting** — show the exact command you will run, give the time estimate from Step 2, and wait for the user to say yes.

Report progress as each batch completes. If batches fail, tell the user exactly which batch IDs failed and that re-running with `--resume` will retry only those.

---

## Step 4: Assemble into sections

**You MUST run this command to split the output into section files.**

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py assemble <OUTPUT_DIR>
```

**Watermark stripping** — if the user mentions watermarks, stamps, or repeated text like "CONFIDENTIAL", "DRAFT", or "SAMPLE DOCUMENT" appearing on most pages, add `--strip-watermarks`:

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py assemble <OUTPUT_DIR> --strip-watermarks
```

For a custom stamp not in the defaults, use `--watermark-pattern`:
```bash
python ... assemble <OUTPUT_DIR> --watermark-pattern "YOUR CUSTOM STAMP TEXT"
```

Read the output and report to the user:
- How many section files were created
- Location: `<OUTPUT_DIR>/sections/`
- `index.md` is the table of contents with links to every section
- If watermark stripping ran: how many characters were removed

---

## Step 5: Handle edge cases

**No headings found (output is `sections/document.md`):**
> "The PDF has no headings at any level — all content is in `sections/document.md`. Want me to split it into chunks of ~500 lines instead?"

**Many sections (100+ files):**
> "The PDF produced N section files. That reflects the document's own heading structure. If it's too granular, I can re-assemble grouping only the top-level sections."

**Images not rendering:**
> "Images are in `<OUTPUT_DIR>/images/` and linked as `../images/filename.png`. Open the section files from within `<OUTPUT_DIR>/sections/` for relative paths to resolve correctly."

**Import errors on first run:**
```bash
# Install dependencies first:
.venv/bin/pip install docling pypdfium2 Pillow
# or:
uv pip install docling pypdfium2 Pillow
```
Then re-run the failed step.

---

## One-shot command

For straightforward PDFs when the user just wants it done:

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py full \
  <PDF_PATH> <OUTPUT_DIR> [--no-ocr]
```

Still run `analyze` first to get the time estimate before committing to a full run.

---

## Rules

**Always run immediately (no confirmation needed):**
- `analyze` — read-only, takes < 2 seconds, always safe
- Checking whether `.venv/bin/python` exists
- Reading output files after conversion

**Always confirm before running:**
- `run` or `full` on any PDF — show exact command + time estimate, wait for yes
- Overwriting an existing `OUTPUT_DIR` that has no `.job_state.json`

**Never:**
- Skip `analyze` and estimate page count or conversion time yourself
- Run with OCR on a `Text-based: True` PDF — it is 15× slower with no quality benefit
- Modify the source PDF
- Delete `<OUTPUT_DIR>/images/` — images are linked from section files and will break
