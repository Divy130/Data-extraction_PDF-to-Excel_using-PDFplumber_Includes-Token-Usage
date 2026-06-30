# pdf-to-excel — project guide for Claude

This project extracts structured data from PDFs and writes it into Excel
workbooks (`.xlsx`) using the **pdf-extractor agent** (Claude Code).
No Anthropic API key is needed — Claude Code does the extraction directly.

## Stack

- **Python 3.11+**
- **pdfplumber** — fallback PDF text reader (used by legacy CLI only)
- **openpyxl** — Excel writer
- **pytest** — testing

## Primary workflow — agent-based extraction

**Drop PDFs into `input/` then type:**
```
/extract-pdf
```

The `pdf-extractor` agent reads each PDF, extracts all tables, writes Excel,
archives the PDF, and logs token usage. Output Excel filename matches the
input PDF filename exactly (same name, `.xlsx` extension).

```
input/Annual Report 2024.pdf  →  out/Annual Report 2024.xlsx
```

**View token usage:**
```
/show-token-log
```

## How token optimization works

- **New format** (first time): agent reads full PDF, saves schema to `cache/<slug>.json` (~6k–15k tokens)
- **Known format** (repeat): agent loads schema, reads only target pages (~900–3k tokens — 5–10x cheaper)
- Token usage per file saved to `cache/token_log.json` automatically

## Helper scripts (called by /extract-pdf automatically)

| Script | Purpose |
|---|---|
| `write_excel.py` | Writes agent JSON output to formatted .xlsx |
| `log_token.py` | Appends token usage record to `cache/token_log.json` |
| `archive_pdf.py` | Moves processed PDF to `input/Archive/` |

## Repo layout

```
input/                         # Drop PDFs here
  Archive/                     # Processed PDFs move here automatically
out/                           # Excel output (same filename as input PDF)
cache/                         # Schema cache + token log
  <slug>.json                  # One schema file per PDF format
  token_log.json               # Token usage history

write_excel.py                 # Excel writer script
log_token.py                   # Token logger script
archive_pdf.py                 # Archive mover script

src/pdf_to_excel/              # Legacy pdfplumber pipeline (python -m pdf_to_excel)
  base.py
  registry.py
  __main__.py
  <sourceId>/
    models.py / regions.py / extractor.py / excel_writer.py / __init__.py

.claude/
  agents/
    pdf-extractor.md           # Agent: reads PDF, extracts data, logs tokens
    pdf-analyst.md             # Agent: layout analysis only (used by /add-pdf-source)
    extractor-builder.md       # Agent: generates legacy pdfplumber extractor code
    excel-writer-builder.md
    test-builder.md
    extractor-auditor.md
  commands/
    extract-pdf.md             # /extract-pdf — main extraction command
    show-token-log.md          # /show-token-log — view token history
    add-pdf-source.md          # /add-pdf-source — legacy onboarding workflow
    analyze-pdf.md / gen-extractor.md / gen-tests.md / audit-extractor.md
```

## Coding conventions (enforced by hooks)

- `pdfplumber.open(...)` MUST be inside a `with` block
- No bare `except:` — always specify the exception class
- No hardcoded absolute paths in `src/` — use `pathlib.Path`
- No `print(...)` in `src/` — use `log = logging.getLogger(__name__)`
- Models use `@dataclass(frozen=True)`
- Money fields are `decimal.Decimal`, NOT `float`
- Date fields are `datetime.date` / `datetime.datetime`, NOT `str`

## Legacy CLI (pdfplumber-based, for already-onboarded sources)

```
python -m pdf_to_excel                          # batch all PDFs in input/
python -m pdf_to_excel path/to/some.pdf        # single file
python -m pdf_to_excel <source_id> <pdf> <xlsx> # explicit
```
