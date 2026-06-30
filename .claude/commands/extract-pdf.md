Extract data from one or more PDFs using the pdf-extractor agent and write results to Excel.

This command replaces the pdfplumber-based extraction pipeline. The agent reads the PDF directly,
uses a cached schema if the format is known (fewer tokens), or builds a new schema if not (more tokens, saved for next time).
Token usage is recorded to cache/token_log.json after every run.

## Usage

```
/extract-pdf                          # process all PDFs in input/
/extract-pdf path/to/file.pdf         # process one specific PDF
```

## What this command does — step by step

1. **Resolve PDF(s) to process**
   - If a path argument is given: use that single PDF
   - If no argument: scan `input/*.pdf` (skip `input/archive/`)
   - If no PDFs found: report and stop

2. **For each PDF**:

   a. **Determine cache directory**
      - `cacheDir`: absolute path to `cache/` folder
      - The agent will fingerprint the PDF and find a matching template itself — no slug needed
      - Log: `[scanning cache for matching template...]`

   b. **Run the `pdf-extractor` agent** with:
      - `pdfPath`: absolute path to the PDF
      - `cacheDir`: absolute path to `cache/`
      - `tokenLogPath`: `cache/token_log.json`
      - `pdfName`: PDF filename

   c. **Parse the agent's JSON output**
      - The agent returns a JSON object: `{ "Sheet Name": [{...}, ...], ... }`

   d. **Write Excel output** by running:
      ```
      python write_excel.py "<absolute_json_data_path>" "<absolute_output_xlsx_path>"
      ```
      - Output path: `out/<pdf_stem>.xlsx` — **same name as the input PDF, just .xlsx extension**
      - Example: `input/Annual Report 2024.pdf` → `out/Annual Report 2024.xlsx`
      - First save the agent's JSON output to a temp file, then call write_excel.py

   e. **Move processed PDF to archive** by running this Bash command:
      ```
      python archive_pdf.py "<absolute_pdf_path>"
      ```
      This moves the file to `input/Archive/<stem>_Archive.pdf` automatically.

   f. **Log token usage** by running:
      ```
      python log_token.py "<pdf_name>" "<mode>" <pages_read> <rows_extracted> <estimated_tokens>
      ```

   g. **Report result**
      - Print: `✓ <pdf_name> → out/<stem>.xlsx  [new/known format | ~N tokens]`

3. **After all PDFs are processed — print token summary**

   Read `cache/token_log.json` and show the last N entries (one per PDF just processed):

   ```
   ── Token Usage Summary ──────────────────────────────
   File                          Mode     Pages  Rows   Est. Tokens
   Annual Report 2024.pdf        new      8      142    ~6,400
   Annual Report 2023.pdf        known    3      142    ~900
   Proxy Statement.pdf           new      12     310    ~9,600
   ─────────────────────────────────────────────────────
   Total this run: ~16,900 tokens
   ```

## Important

- Never call the Anthropic API — extraction is done by the pdf-extractor agent (Claude Code) only
- The schema cache is the key to token savings — protect it. Never delete `cache/*.json` unless resetting a format
- If the agent returns malformed JSON, report the error and skip that PDF — do not crash
- Always write the token log entry even if Excel writing fails

$ARGUMENTS
