# Large PDF Converter — AI Agent Skill

Convert any-size PDF into organized, per-section Markdown files — with real images extracted and linked — using your AI coding assistant.

Works with **Claude Code** and **IBM Bob**. Drop the skill into your workspace and your agent handles everything: analyzing the PDF, converting in crash-safe batches, extracting images, and splitting output by document section.

---

## The problem this solves

In enterprise and technical work, some of the most important documents are also the largest — Business Requirements Documents (BRDs), system specifications, compliance frameworks, product manuals — often running into hundreds or thousands of pages. When you need to feed these into an AI assistant, a RAG pipeline, or any downstream tool, the first step is converting them to Markdown.

That step is where things break.

Existing PDF-to-Markdown tools — even good ones like Docling — work well on short documents, but start struggling as files grow larger. A 3000-page BRD isn't just "a bigger file"; it pushes converters well past the scenarios they were designed for. What you typically end up with is one of these:

- The tool crashes or hangs partway through, with no way to resume where it left off — so you start over, or give up.
- The conversion finishes, but the output is a single flat Markdown dump with scattered content and no structure — sections that existed in the PDF are gone, headings are missing, tables are broken.
- Watermarks and confidentiality stamps baked into every page (common in draft BRDs and licensed documents) get extracted as visible text, polluting every paragraph of the output.
- Embedded images are either dropped entirely or replaced with placeholder comments that go nowhere.

The result is a Markdown file that technically exists but isn't usable — an AI reading it gets confused by the noise, a search index can't find sections that should be there, and any tool expecting structure gets garbage.

This skill was built specifically for this situation. It converts large PDFs in resumable batches so a crash doesn't cost you hours of work, reconstructs the document's heading structure into proper per-section files, strips watermarks during assembly, extracts real images, and produces output that is actually ready for further use.

![Problem and solution illustration](media/problem-solution.png)

---

## What it does

- **Analyzes** the PDF before touching it — page count, file size, text vs scanned, TOC
- **Converts** in resumable batches using [Docling](https://github.com/DS4SD/docling) — crash mid-run, pick up where you left off
- **Extracts images** from every page and replaces `<!-- image -->` placeholders with real inline image references
- **Assembles** output into per-section Markdown files split on document headings, plus an `index.md` with a linked table of contents

**Tested on 3290-page PDFs.** Default batch size auto-scales with document size.

![Workflow comic strip](media/work-flow.png)

---

## Output structure

```text
output/
├── .job_state.json          ← resume state (tracks completed batches)
├── images/
│   ├── p0004_02.png         ← extracted images, named by page + object index
│   └── ...
├── batch_001.md             ← intermediate batch files (patched with real images)
├── batch_002.md
├── ...
└── sections/
    ├── index.md             ← table of contents with links
    ├── 01_introduction.md
    ├── 02_requirements.md
    └── ...
```

---

## Installation

### Step 1: Copy the skill into your project

```bash
# Clone this repo
git clone <repo-url> large-pdf-converter-skill

# Copy the skill folder into your project's .claude/skills/
cp -r large-pdf-converter-skill/.claude/skills/large-pdf-converter your-project/.claude/skills/

# If you use IBM Bob, also copy the Bob skill:
cp -r large-pdf-converter-skill/.bob/skills/large-pdf-converter your-project/.bob/skills/
```

### Step 2: Check and install dependencies

Run the built-in setup command — it checks your Python version and installs anything missing:

```bash
python .claude/skills/large-pdf-converter/scripts/convert.py setup
```

Expected output when ready:

```text
Python 3.x.x
  [OK]  docling
  [OK]  pypdfium2
  [OK]  Pillow

All dependencies installed. Ready to convert.
```

If packages are missing, the command installs them automatically. Run `setup` again to confirm before starting a conversion.

> **Note:** `docling` downloads ~400 MB of ML model weights on first run. This is a one-time download cached locally.

### Step 3: Use it

Ask your agent:

```text
Convert sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to markdown, save to output/novabank-brd, strip watermarks
```

A sample PDF is included at `sample-big-pdf/` so you can try it immediately. The skill picks up automatically from its description.

---

## Usage

### Via your AI agent (recommended)

See [docs/sample-prompts.md](docs/sample-prompts.md) for ready-to-use prompts. Examples:

```text
Analyze sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf and tell me how long conversion will take

Convert sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to markdown, output to output/novabank-brd, strip watermarks

Convert only the first 20 pages of sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to output/novabank-test so I can check quality first

The conversion at output/novabank-brd was interrupted — resume it
```

### Direct CLI

The Python CLI can also be used standalone:

```bash
# Check Python + dependencies
python .claude/skills/large-pdf-converter/scripts/convert.py setup

# Analyze a PDF (fast, read-only)
python .claude/skills/large-pdf-converter/scripts/convert.py analyze path/to/file.pdf

# Convert in batches (creates .job_state.json for resume support)
python .claude/skills/large-pdf-converter/scripts/convert.py run \
  path/to/file.pdf output/dir --batch-size 100 --no-ocr

# Stitch batches and split into sections
python .claude/skills/large-pdf-converter/scripts/convert.py assemble output/dir

# Strip watermarks during assembly
python .claude/skills/large-pdf-converter/scripts/convert.py assemble output/dir --strip-watermarks

# All three steps in one go
python .claude/skills/large-pdf-converter/scripts/convert.py full \
  path/to/file.pdf output/dir --no-ocr

# Resume an interrupted run
python .claude/skills/large-pdf-converter/scripts/convert.py run \
  path/to/file.pdf output/dir --resume
```

### CLI flags

| Flag                          | Default | Description                                  |
| ----------------------------- | ------- | -------------------------------------------- |
| `--batch-size N`              | auto    | Pages per batch (auto-scales with doc size)  |
| `--no-ocr`                    | `True`  | Skip OCR for text-based PDFs (much faster)   |
| `--resume`                    | `False` | Skip already-completed batches               |
| `--strip-watermarks`          | `False` | Remove common watermark patterns on assemble |
| `--watermark-pattern PATTERN` | —       | Custom regex to strip (repeatable)           |

**Auto batch sizes:**

| Pages    | Batch size |
| -------- | ---------- |
| ≤ 100    | whole doc  |
| 100–500  | 50         |
| 500–2000 | 100        |
| 2000+    | 200        |

---

## How it works

Five-stage pipeline, all in Python:

```text
PDF
 │
 ▼
analyzer.py      — pypdfium2: page count, char density, TOC bookmarks
 │
 ▼
planner.py       — compute batch ranges, write .job_state.json
 │
 ▼
converter.py     — Docling: page_range=(start, end) per batch, writes batch_NNN.md
 │
 ▼
extractor.py     — pypdfium2: extract embedded images per page, patch <!-- image -->
 │
 ▼
assembler.py     — stitch batches in order, split on headings, write sections/ + index.md
cleaner.py       — optional watermark stripping before section split
```

**Resume safety:** After every batch, `converter.py` writes the batch status (`done` / `failed`) to `.job_state.json`. On `--resume`, it skips `done` batches and only processes `pending` or `failed` ones.

**Image extraction:** Docling replaces images with `<!-- image -->` placeholders. `extractor.py` uses `pypdfium2` to extract the actual image objects from the same page range and replaces placeholders in order.

**Section splitting:** `assembler.py` splits the stitched markdown on top-level headings (tries `#`, then `##`, then `###`). If no headings are found, all content goes into `sections/document.md`.

**Watermark stripping:** `cleaner.py` removes repeated stamp text (e.g. `CONFIDENTIAL - DRAFT`, `SAMPLE DOCUMENT`) using regex patterns with flexible whitespace, then collapses blank lines left behind.

---

## Speed

For text-based PDFs with `--no-ocr` (the default):

| Pages | Estimated time |
| ----- | -------------- |
| 50    | ~2 min         |
| 500   | ~17 min        |
| 1000  | ~33 min        |
| 3000  | ~1.7 hrs       |

For scanned PDFs (OCR enabled): multiply by ~15.

---

## Running tests

```bash
# Unit tests only (no PDF required)
pytest tests/

# Integration tests (requires a real PDF)
TEST_PDF=/path/to/your/file.pdf pytest tests/
```

The unit tests cover the planner, assembler, watermark cleaner, and markdown patching logic. Integration tests run Docling conversion and image extraction against a real PDF.

---

## Requirements

- Python 3.10+
- `docling >= 2.101.0`
- `pypdfium2`
- `Pillow`

For Claude Code: Claude Code with skills support enabled.
For IBM Bob: Bob with skills support enabled.

---

## Project structure

```text
.
├── .claude/
│   └── skills/
│       └── large-pdf-converter/
│           ├── SKILL.md              ← Claude skill definition
│           └── scripts/
│               ├── convert.py        ← CLI entry point
│               └── pipeline/
│                   ├── analyzer.py
│                   ├── planner.py
│                   ├── converter.py
│                   ├── extractor.py
│                   ├── assembler.py
│                   └── cleaner.py
├── .bob/
│   └── skills/
│       └── large-pdf-converter/
│           ├── SKILL.md              ← Bob skill definition (identical)
│           └── metadata.json
├── tests/
│   ├── conftest.py
│   ├── test_analyzer.py
│   ├── test_planner.py
│   ├── test_converter.py
│   ├── test_extractor.py
│   ├── test_assembler.py
│   └── test_cleaner.py
├── docs/
│   └── sample-prompts.md             ← ready-to-use prompts
├── media/
│   ├── problem-solution.png          ← before/after illustration
│   └── work-flow.png                 ← 6-step workflow comic strip
├── sample-big-pdf/
│   └── NovaBank_BRD_Sample_Watermarked.pdf  ← sample PDF to try immediately
├── requirements.txt
└── README.md
```

---

## License

MIT
