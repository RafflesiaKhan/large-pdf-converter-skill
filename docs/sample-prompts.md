# Sample Prompts — Large PDF Converter

These are ready-to-use prompts for invoking the `large-pdf-converter` skill in Claude Code or IBM Bob.

A sample watermarked PDF is included at `sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf` so you can try the skill immediately without needing your own document.

---

## Getting started with the sample PDF

**Check dependencies are installed:**
```
use skill .claude/skills/large-pdf-converter

run setup
```

**Analyze the sample PDF before converting:**
```
Analyze sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf and tell me how long conversion will take

use skill .claude/skills/large-pdf-converter
```

**Convert the sample PDF to markdown (strip the watermarks too):**
```
Convert sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to markdown, save output to output/novabank-brd, strip watermarks from the output

use skill .claude/skills/large-pdf-converter
```

**IBM Bob users:**
```
Convert @sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to markdown, save output to output/novabank-brd, strip watermarks

use skill .bob/skills/large-pdf-converter
```

**Quick test on first 20 pages before committing to the full run:**
```
Convert only the first 20 pages of sample-big-pdf/NovaBank_BRD_Sample_Watermarked.pdf to output/novabank-test so I can check the quality first

use skill .claude/skills/large-pdf-converter
```

---

## Using your own PDF

**Basic conversion:**
```
Convert path/to/your-document.pdf to markdown, save output to output/your-document
```

**Large PDF (1000+ pages), explicit batch size:**
```
Convert docs/product-manual.pdf to markdown, output to output/manual, use batch size 100
```

**Scanned document (needs OCR):**
```
Convert scanned-archive/contracts-2020.pdf to markdown at output/contracts — it's a scanned document so use OCR
```

**PDF with watermarks or stamps:**
```
Convert docs/report.pdf to markdown at output/report and strip any watermarks or confidential stamps from the output
```

**Custom watermark text:**
```
Convert docs/report.pdf to markdown at output/report and strip the watermark pattern "INTERNAL USE ONLY"
```

---

## Resume after crash

**Pick up where it left off:**
```
The PDF conversion at output/novabank-brd was interrupted. Resume it.
```

**Check which batches failed and retry:**
```
The conversion at output/novabank-brd had some failures. Show me which batches failed and resume from those.
```

---

## Output inspection

**After conversion, review the structure:**
```
Show me the index.md from output/novabank-brd/sections/ and summarize what sections were found
```

**Too many sections — merge them:**
```
The conversion at output/novabank-brd produced 80 section files, which is too many. Merge them at the ## heading level instead.
```

**No sections found:**
```
The conversion at output/novabank-brd only produced document.md with no sections. Split it into chunks of 500 lines each.
```

---

## Tips

- For text-based PDFs (not scanned), the converter automatically skips OCR — it runs at ~2 seconds per page.
- For scanned PDFs, OCR adds ~30 seconds per page. A 100-page scanned document takes ~50 minutes.
- If a run is interrupted, always use `--resume` — it skips already-completed batches and only retries failures.
- The sample PDF (`NovaBank_BRD_Sample_Watermarked.pdf`) has watermarks on nearly every page. Use `--strip-watermarks` or mention it in your prompt to clean them from the output.
- Images are saved to `<output>/images/` and linked inline in the markdown using relative paths. Open section files from within the output directory for images to render correctly.
