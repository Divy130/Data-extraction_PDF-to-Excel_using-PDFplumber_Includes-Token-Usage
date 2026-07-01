# PDF-to-Excel Project - Prompt Templates

**Project:** PDF-to-Excel Document Extraction using PDFplumber  
**Version:** 2.0 (Agent-based with Claude)  
**Date:** 2026-07-01

---

## Table of Contents

1. [General Project Context Template](#general-project-context-template)
2. [PDF Extraction Prompts](#pdf-extraction-prompts)
3. [PDF Analysis Prompts](#pdf-analysis-prompts)
4. [Code Generation Prompts](#code-generation-prompts)
5. [Testing & QA Prompts](#testing--qa-prompts)
6. [Troubleshooting Prompts](#troubleshooting-prompts)
7. [Documentation Prompts](#documentation-prompts)
8. [Integration Prompts](#integration-prompts)

---

## General Project Context Template

### For All Claude Interactions

Use this template to prime Claude with project context:

```markdown
You are assisting with the PDF-to-Excel project — an intelligent document 
extraction system that converts PDFs to Excel workbooks using Claude Code agents.

PROJECT BASICS:
- Tech Stack: Python 3.11+, pdfplumber, openpyxl, pytest
- Architecture: Agent-based extraction with schema caching
- Token Optimization: 5-10x cost reduction on repeated formats via template reuse
- Primary Workflow: /extract-pdf (batch PDF processing)
- Onboarding Workflow: /add-pdf-source (new format setup)

KEY PRINCIPLES:
1. Schema Caching — store & reuse PDF structure across years/editions
2. Type Safety — frozen dataclasses, Decimal for money, date for dates
3. Agent-First — Claude agents handle analysis, not hardcoded rules
4. Modular — each step (extract, format, log, archive) is independent
5. Auditable — generated code passes 20-point quality checklist

CODING CONVENTIONS (Enforced):
✓ pdfplumber.open() MUST be in `with` block
✓ No bare `except:` — always specify exception class
✓ No hardcoded absolute paths — use pathlib.Path
✓ No `print()` in src/ — use logging.getLogger(__name__)
✓ Dataclasses must have `@dataclass(frozen=True)`
✓ Money fields: decimal.Decimal (NOT float)
✓ Date fields: datetime.date / datetime.datetime (NOT str)

FOLDER STRUCTURE:
- input/ → Drop PDFs here
- out/ → Excel output files
- cache/ → Schema templates & token_log.json
- src/pdf_to_excel/ → Legacy pdfplumber extractors
- .claude/ → Agent & command definitions
- tests/ → Test suite with fixtures
- Conversation/ → Project documentation

CURRENT STATE:
- GitHub: https://github.com/Divy130/Data-extraction_PDF-to-Excel_using-PDFplumber_Includes-Token-Usage
- Schema templates available: global_fund_*, pdf_solutions_*, pdfs_10k_*
- Token tracking: cache/token_log.json (append-only)
- Latest docs: Conversation/PDF-to-Excel-Project-Documentation.md
```

---

## PDF Extraction Prompts

### 1. Extract Single PDF

```markdown
I want to extract data from a PDF using the PDF-to-Excel project.

PDF Details:
- File: {PDF_FILENAME}
- Location: {ABSOLUTE_PATH}
- Format: {DESCRIPTION - e.g., "Annual Financial Report"}
- Expected sheets: {LIST_OF_SHEETS}

What I need:
1. Check if this format is in cache (schema already exists)
2. If known format: extract using cached template
3. If new format: analyze, build schema, then extract
4. Output Excel to out/{FILENAME}.xlsx
5. Log token usage to cache/token_log.json

Please:
- Use the pdf-extractor agent
- Return extraction mode (new vs known)
- Show token usage estimate
- Confirm output Excel was created
```

### 2. Batch Extract Multiple PDFs

```markdown
I want to batch extract multiple PDFs to Excel using the project's caching 
strategy to optimize token usage.

PDFs to Process:
1. {PDF_1} - {DESCRIPTION}
2. {PDF_2} - {DESCRIPTION}
3. {PDF_3} - {DESCRIPTION}

Context:
- These files have {SAME_FORMAT / DIFFERENT_FORMATS}
- Previous extractions available in cache/
- I want to minimize token consumption

Process Each PDF:
1. Fingerprint first 3 pages
2. Search cache/ for matching template
3. If match found: use cached template (cheap)
4. If no match: build new schema (expensive, then cache)
5. Extract data → JSON
6. Call write_excel.py to format Excel
7. Archive PDF to input/Archive/
8. Log token usage

Report:
- Mode for each file (new vs known)
- Total tokens used vs estimated savings
- File-by-file summary table
```

### 3. Extract with Custom Output Format

```markdown
Extract PDF data with custom Excel formatting requirements.

PDF: {FILENAME}
Format Details: {DESCRIPTION}

Custom Requirements:
- Sheet names: {LIST}
- Column order: {PRIORITY}
- Header styling: {COLOR, FONT, ALIGNMENT}
- Freeze panes: {ROW_NUMBER}
- Column widths: {SPECIFIC_WIDTHS_OR_AUTO}
- Data formats: {CURRENCY / DATE / NUMBER FORMATS}

Please:
1. Analyze PDF and extract data
2. Use excel-writer-builder to customize Excel output
3. Apply styling & formatting to match requirements
4. Save to out/{FILENAME}.xlsx
5. Confirm formatting matches requirements

Expected output: Excel file with {SHEET_COUNT} sheets, styled headers, 
proper data types, and optimal column widths.
```

---

## PDF Analysis Prompts

### 1. Analyze PDF Layout Only

```markdown
I want to understand the structure of a PDF before extracting data.

PDF: {FILENAME}
Purpose: {WHY_YOU_NEED_ANALYSIS}

Please analyze and provide:

1. FILE OVERVIEW
   - Page count, orientation, encoding
   - Text-based or scanned/image-only?
   - Any special encoding issues?

2. REGION MAP
   - Identify distinct page layouts
   - Map regions with bounding boxes (PDF points)
   - Examples: Header, Body Table, Footer Totals, etc.

3. FIELD INVENTORY
   - List all extractable fields
   - For each field: anchor method, type, example value
   - Note any fields that are ambiguous

4. TABLE INVENTORY
   - Identify repeating tables
   - List columns (name, type, example)
   - Row detection rules (how to identify real data vs subtotals)
   - Multi-page continuation handling
   - Recommended pdfplumber table_settings

5. PROPOSED EXCEL LAYOUT
   - Suggest sheet names & column structure
   - Map source fields to Excel columns
   - Recommend formatting (date, currency, etc.)

6. EXTRACTION STRATEGY
   - For each region: recommend approach
     • pdfplumber.extract_tables() with settings
     • page.extract_text() + regex
     • page.crop(bbox).extract_text()
     • pdfplumber.extract_words()
   - Explain why each approach

7. EDGE CASES & WARNINGS
   - Multi-line cells?
   - Missing fields on some pages?
   - Currency symbols inside numbers?
   - Rotated content?
   - Page breaks splitting records?

Output Format: Markdown analysis document (no code)
```

### 2. Compare PDF to Template

```markdown
I have a PDF and want to know if it matches an existing extraction template 
in cache/ to enable schema reuse.

PDF: {NEW_FILENAME}
Suspected Template: {TEMPLATE_NAME_OR_SEARCH_TERM}

Please:

1. Read first 3 pages of the PDF
2. Build fingerprint:
   - Title/organization name
   - Key section headings (first 5)
   - First table column names

3. Compare against cache/{TEMPLATE}.json
   - Match criteria: need 2+ of (title, headings, columns)
   - Show overlap analysis

4. Report:
   - Is this a match? (YES / NO / MAYBE)
   - Confidence score (0-100%)
   - Which fingerprint elements matched?
   - If MAYBE: which elements need clarification?

5. If match: provide cached schema and extraction strategy
6. If no match: recommend building new template

This helps us reuse schemas and reduce token costs by 5-10x.
```

---

## Code Generation Prompts

### 1. Generate Extractor for New Source

```markdown
I want to onboard a new PDF source and generate all extraction code.

Source Details:
- Source ID: {SNAKE_CASE_ID} (e.g., vendor_invoices, acme_reports)
- Domain: {DESCRIPTION}
- Sample PDF: {ABSOLUTE_PATH}
- Existing analysis: [PASTE_MARKDOWN_FROM_PDF_ANALYST_OUTPUT]

Please generate:

1. src/pdf_to_excel/{SOURCE_ID}/models.py
   - Frozen dataclasses for each logical record type
   - Precise types: date, Decimal (not float), int, str
   - Include docstrings (one line max)

2. src/pdf_to_excel/{SOURCE_ID}/regions.py
   - Constants: PAGE_HEADER_BBOX, TABLE_BODY_BBOX, etc.
   - TABLE_SETTINGS dict for pdfplumber.extract_tables()
   - Regex patterns: RE_INVOICE_NUMBER, RE_DATE, etc.

3. src/pdf_to_excel/{SOURCE_ID}/extractor.py
   - Main Extractor class (inherit from base.Extractor)
   - extract() method: returns dict[str, list[dict]]
   - Use pdfplumber with `with` block
   - Use logging (not print)
   - Path handling with pathlib.Path

4. src/pdf_to_excel/{SOURCE_ID}/excel_writer.py
   - format_workbook() function
   - Header styling (font, fill, alignment)
   - Column widths per sheet
   - Freeze panes positioning
   - Data type formatting

5. src/pdf_to_excel/{SOURCE_ID}/__init__.py
   - Export Extractor class

6. Patch src/pdf_to_excel/registry.py
   - Add {SOURCE_ID}: {SourceIdExtractor} entry

Requirements:
✓ All coding conventions enforced
✓ Type annotations required
✓ Frozen dataclasses only
✓ No hardcoded paths
✓ No print() in src/
✓ Use Decimal for money, date for dates
✓ Comprehensive docstrings (1 line max)
```

### 2. Generate Test Suite

```markdown
Generate comprehensive pytest test suite for PDF extraction.

Source: {SOURCE_ID}
Extractor path: src/pdf_to_excel/{SOURCE_ID}/extractor.py
Sample PDF: tests/fixtures/{SOURCE_ID}.pdf
Expected output: tests/fixtures/{SOURCE_ID}.xlsx (golden file)

Please generate tests/test_{SOURCE_ID}_extractor.py with:

1. GOLDEN FILE TEST
   - Extract sample PDF
   - Compare output to golden .xlsx file
   - Verify all sheets & rows match

2. FIELD-LEVEL ASSERTIONS
   - Check each field type (date, Decimal, int, str)
   - Verify value ranges (dates in expected range, amounts > 0)
   - Check for required fields (non-null)

3. EDGE CASE TESTS
   - Missing fields on some rows
   - Multi-line cells in tables
   - Multi-page table continuation
   - Empty sheets
   - Special characters & encoding issues

4. REGRESSION TESTS
   - Verify formatting consistency
   - Check header styling
   - Confirm freeze panes positioning

5. ERROR HANDLING TESTS
   - Malformed PDF input
   - Missing required fields
   - Invalid data types

Test Structure:
- Use pytest fixtures for setup/teardown
- Mock pdfplumber for isolation tests
- Use golden file comparison for integration tests
- Clear test names: test_<scenario>_<expectation>()

Run Tests:
pytest tests/test_{SOURCE_ID}_extractor.py -v --tb=short
```

### 3. Refactor Existing Extractor

```markdown
I want to improve an existing extractor code for {SOURCE_ID}.

Current Issues:
- {LIST_ISSUES}

Goals:
- {LIST_IMPROVEMENTS}

Current Code:
[PASTE_EXTRACTOR_CODE]

Please:

1. Identify problems:
   - Code style violations
   - Type safety issues
   - Performance bottlenecks
   - Missing error handling
   - Regex complexity

2. Refactor:
   - Apply project conventions
   - Simplify regex patterns
   - Improve variable names
   - Add docstrings (1 line max)
   - Extract magic numbers to constants

3. Show:
   - Before/after comparison
   - Why each change
   - Estimated performance impact

4. Generate refactored files:
   - models.py (if models changed)
   - regions.py (if constants changed)
   - extractor.py (main logic)

5. Ensure:
   - All tests still pass
   - Token usage unchanged or improved
   - No breaking changes to API
```

---

## Testing & QA Prompts

### 1. Run Extraction Audit

```markdown
Audit the generated {SOURCE_ID} extractor code against project quality 
standards.

Extractor path: src/pdf_to_excel/{SOURCE_ID}/
Test file: tests/test_{SOURCE_ID}_extractor.py
Sample PDF: tests/fixtures/{SOURCE_ID}.pdf

Please run the extractor-auditor checklist:

QUALITY CHECKS (20 items):
☐ Dataclasses frozen? (@dataclass(frozen=True))
☐ All type annotations present?
☐ No hardcoded absolute paths? (use pathlib.Path)
☐ No `print()` in src/? (use logging)
☐ No bare `except:`? (specify exception class)
☐ pdfplumber.open() in `with` block?
☐ Regex patterns compile without error?
☐ TABLE_SETTINGS valid for pdfplumber?
☐ Money fields use Decimal? (not float)
☐ Date fields use datetime.date/datetime? (not str)
☐ Models have docstrings? (max 1 line)
☐ Extractors inherit from base.Extractor?
☐ extract() returns correct type? (dict[str, list[dict]])
☐ Excel formatting consistent across sheets?
☐ Column widths reasonable? (max 60 chars)
☐ Freeze panes at row 2? (A2)
☐ Header row styled? (bold, #2E75B6, white text)
☐ No unused imports?
☐ No TODO/FIXME comments?
☐ Tests pass? (pytest -v)

For each check: Report PASS ✓ or FAIL ✗ with file:line evidence

Stop if ANY FAIL — provide fix suggestion before re-auditing.
```

### 2. Test Token Usage

```markdown
I want to test token usage on {SOURCE_ID} extraction to verify caching 
effectiveness.

Scenario:
- Extract same PDF twice
- Compare token costs (should be ~90% cheaper on second run)

PDF: {FILENAME}
Location: input/{FILENAME}

Please:

1. First run:
   - Extract PDF (should build new schema)
   - Log token usage
   - Verify cache/{TEMPLATE}.json created

2. Second run:
   - Extract same PDF again
   - Log token usage
   - Verify cache template is reused

3. Report:
   - First run tokens: ~{ESTIMATE}
   - Second run tokens: ~{ESTIMATE}
   - Savings: {PERCENTAGE}%
   - Table format:
     | File | Mode | Pages | Rows | Tokens |
     |------|------|-------|------|--------|
     | ... | new | X | Y | Z |
     | ... | known | X | Y | Z |

4. Verify cache/token_log.json:
   - Both runs logged
   - Timestamps recorded
   - Tokens accurately estimated
```

---

## Troubleshooting Prompts

### 1. Debug Extraction Failure

```markdown
Extraction failed for {FILENAME}. Help me diagnose.

Error Message:
[PASTE_ERROR_TEXT]

PDF Details:
- Filename: {FILENAME}
- Size: {SIZE_MB}
- Page count: {PAGES}
- Format type: {DESCRIPTION}
- Is it scanned/image-only? {YES/NO/UNSURE}

What I've tried:
1. {STEP_1}
2. {STEP_2}
3. {STEP_3}

Questions:
- Is this a PDF text-extraction issue?
- Is the template schema corrupted?
- Is there a regex pattern mismatch?
- Should I rebuild the template?

Please:

1. Analyze the error
   - Root cause assessment
   - Is it a known issue?

2. Troubleshooting steps:
   - Check cache/ for valid template
   - Verify PDF is text-based (not scanned)
   - Test regex patterns manually
   - Check table extraction settings
   - Review error logs

3. Suggest fix:
   - Delete & rebuild schema?
   - Update regex patterns?
   - Adjust table_settings?
   - Enable OCR (if scanned)?

4. Verify fix:
   - Test extraction with corrected config
   - Confirm token usage is reasonable
   - Validate output Excel file
```

### 2. Fix Regex Pattern

```markdown
A regex pattern in {SOURCE_ID}/regions.py is not matching correctly.

Current Pattern:
{REGEX_PATTERN}

Expected Matches:
- {EXAMPLE_1_TEXT} → {EXPECTED_CAPTURE}
- {EXAMPLE_2_TEXT} → {EXPECTED_CAPTURE}
- {EXAMPLE_3_TEXT} → {EXPECTED_CAPTURE}

Actual Matches:
- {EXAMPLE_1_TEXT} → {ACTUAL_CAPTURE} ✗
- {EXAMPLE_2_TEXT} → {ACTUAL_CAPTURE} ✓
- {EXAMPLE_3_TEXT} → {ACTUAL_CAPTURE} ✗

Please:

1. Debug the pattern
   - What's failing?
   - Why?
   - Edge cases?

2. Propose fix
   - New regex pattern
   - Explanation
   - Test against all examples

3. Refactor regions.py
   - Add the corrected pattern
   - Update docstring with examples
   - Ensure pattern compiles

4. Update extractor.py (if needed)
   - Does parsing logic change?
   - Any type conversions affected?

5. Test
   - Verify all examples pass
   - Run pytest
   - Check token usage unchanged
```

### 3. Resolve Type Mismatch

```markdown
Data extraction is producing wrong types for {FIELD_NAME}.

Expected Type: {EXPECTED_TYPE} (e.g., Decimal, date, int)
Actual Type: {ACTUAL_TYPE}
Example Value: {VALUE}

Issue:
- {DESCRIPTION_OF_PROBLEM}

Context:
- Source field: {PDF_FIELD}
- Extractor method: {EXTRACTION_METHOD}
- Model definition: {MODEL_FIELD}

Please:

1. Trace the issue
   - Where is type conversion failing?
   - Is regex capturing correctly?
   - Is parsing logic correct?

2. Fix the code:
   - Update regex (if capture issue)
   - Update parsing logic (if conversion issue)
   - Update model type (if schema wrong)

3. Show changes:
   - Which file(s) changed?
   - Before/after code
   - Why this fixes it

4. Test:
   - Verify type is correct
   - Run pytest
   - Extract sample PDF again
   - Verify Excel column format matches type
```

---

## Documentation Prompts

### 1. Document Extractor Implementation

```markdown
I want to document the {SOURCE_ID} extractor implementation for my team.

Extractor: src/pdf_to_excel/{SOURCE_ID}/

Please create documentation covering:

1. OVERVIEW
   - What does this source extract?
   - What are the main data entities?
   - How many sheets & rows typical?

2. EXTRACTION STRATEGY
   - Which pages contain data?
   - How is each sheet extracted?
   - Special handling (multi-page tables, etc.)?

3. FIELD MAPPINGS
   - Source field → Excel column mapping
   - How is each field extracted?
   - Any transformations applied?

4. EDGE CASES
   - Known limitations?
   - Missing fields handled how?
   - Multi-line cells?
   - Encoding issues?

5. PERFORMANCE
   - Typical token cost? (new vs known format)
   - Estimated extraction time?
   - Caching benefits?

6. TROUBLESHOOTING
   - Common failures & fixes?
   - How to debug?
   - When to rebuild schema?

7. EXAMPLES
   - Sample input (PDF page)
   - Sample output (Excel rows)
   - Expected values

Format: Markdown document for Conversation/
Include: Code snippets, screenshots, examples
```

### 2. Update Project README

```markdown
Update the project README.md with current status.

Current Content: [PASTE_EXISTING_README_OR_STATE_NONE]

Information to Include:

1. PROJECT OVERVIEW
   - What it does (1 paragraph)
   - Key innovation (schema caching, token savings)
   - Use cases

2. QUICK START
   - Installation: git clone + pip install
   - Usage: /extract-pdf, /add-pdf-source
   - Example extraction

3. FEATURES
   - Agent-based PDF extraction
   - Schema caching (5-10x savings)
   - Token tracking
   - Type-safe models
   - Batch processing

4. TECH STACK
   - Python 3.11+
   - pdfplumber, openpyxl, pytest
   - Claude Code agents (Sonnet)

5. FOLDER STRUCTURE
   - input/ → output files explanation
   - src/ → legacy pdfplumber extractors
   - .claude/ → agents & commands
   - tests/ → test suite

6. WORKFLOWS
   - Extraction: /extract-pdf (with steps)
   - Onboarding: /add-pdf-source (with steps)
   - Analysis only: /analyze-pdf

7. TOKEN OPTIMIZATION
   - How caching works
   - Real example (10 reports)
   - Cost breakdown

8. DOCUMENTATION
   - Link to comprehensive guide
   - Link to prompt templates
   - Link to GitHub repo

9. CONTRIBUTING
   - Coding conventions
   - How to add new source
   - Testing requirements

Format: Standard GitHub README.md
Include: Code blocks, tables, links, badges
```

---

## Integration Prompts

### 1. Integrate New Data Source

```markdown
I want to integrate a new data source into the extraction pipeline.

Source Name: {SOURCE_NAME}
Source ID: {SNAKE_CASE_ID}
Sample PDF: {ABSOLUTE_PATH}
Target Excel sheets: {LIST}

Integration Steps:

1. ANALYZE
   - Run /analyze-pdf on sample
   - Review layout analysis
   - Confirm understanding with team

2. GENERATE CODE
   - Run /gen-extractor
   - Generate: models.py, regions.py, extractor.py, excel_writer.py
   - Patch registry.py

3. GENERATE TESTS
   - Run /gen-tests
   - Create golden file (expected output)
   - Verify tests pass

4. AUDIT CODE
   - Run /audit-extractor
   - Fix any FAIL items
   - Re-audit until PASS

5. INTEGRATE
   - Update registry if not done
   - Verify import works
   - Test CLI: python -m pdf_to_excel {SOURCE_ID} {PDF} out.xlsx

6. DOCUMENT
   - Create source-specific doc
   - Add to README
   - Document special handling

7. DEPLOY
   - Commit to git
   - Push to GitHub
   - Ready for production extraction

Please guide me through each step.
```

### 2. Connect to External System

```markdown
I want to connect the PDF extraction output to an external system.

Target System: {SYSTEM_NAME}
Connection Type: {API / DATABASE / FILE_STORAGE / etc.}
Authentication: {METHOD}
Data Format: {CSV / JSON / DATABASE_RECORD / etc.}

Integration Points:

1. OUTPUT MAPPING
   - Excel sheets → target data model
   - Column renames needed?
   - Data type transformations?

2. EXPORT LOGIC
   - After Excel generation, export to {SYSTEM}
   - Which sheets? (all or specific?)
   - How to handle errors?

3. ERROR HANDLING
   - What if export fails?
   - Should we retry?
   - Fallback location?

4. LOGGING
   - Log export success/failure
   - Record which files were exported
   - Track timestamps

5. SCHEDULING
   - Run extraction automatically?
   - When (hourly, daily, on-demand)?
   - Notifications (email on success/failure)?

Please:
- Design the integration architecture
- Show code (Python, new helper script or API client)
- Explain error handling
- Suggest testing strategy
```

---

## Quick Reference: Template Placeholders

Use these placeholders in any prompt:

```markdown
{PDF_FILENAME}              - Name of PDF file (e.g., "2024-Annual-Report.pdf")
{ABSOLUTE_PATH}             - Full file path (e.g., "C:\Users\...\file.pdf")
{SOURCE_ID}                 - Snake case source ID (e.g., "vendor_invoices")
{SOURCE_NAME}               - Human-readable name (e.g., "Vendor Invoices")
{DESCRIPTION}               - Context description (e.g., "Monthly vendor invoices from ACME")
{SHEET_COUNT}               - Number of Excel sheets
{EXPECTED_SHEETS}           - List of sheet names (e.g., "Invoices, LineItems")
{EXPECTED_COLUMNS}          - List of column names
{TEMPLATE_NAME}             - Cached template slug (e.g., "global_fund_annual_financial_report")
{REGEX_PATTERN}             - Regular expression (e.g., r"Invoice\s*#:?\s*(\S+)")
{FIELD_NAME}                - Data field (e.g., "invoice_number")
{EXPECTED_TYPE}             - Data type (e.g., "Decimal, int, date, str")
{ACTUAL_TYPE}               - Wrong type received
{VALUE}                     - Example data value
{ERROR_TEXT}                - Full error message
{PERCENTAGE}                - Numeric percentage (e.g., "76%")
{ISSUE_LIST}                - Bulleted list of problems
{GOAL_LIST}                 - Bulleted list of improvements
{SYSTEM_NAME}               - External system (e.g., "Salesforce", "PostgreSQL")
```

---

## Best Practices for Prompt Writing

### DO ✓
- Be specific about file locations (absolute paths)
- Include examples (sample input/output)
- Mention constraints (type safety, token limits)
- Ask for verification steps
- Provide context (why you need it)
- Break complex tasks into steps
- Use code blocks for code passages
- Reference project conventions

### DON'T ✗
- Be vague ("extract this PDF")
- Assume context is known
- Skip error conditions
- Ignore type safety
- Mix multiple unrelated tasks
- Use relative paths
- Forget to ask for logging/tracking
- Ignore token optimization

---

## Example Complete Prompt

### Real-World Scenario

```markdown
TASK: Extract quarterly financial reports and integrate with accounting system

CONTEXT:
I'm using the PDF-to-Excel project to extract quarterly financial reports 
from {VENDOR_NAME}. These PDFs follow a consistent format each quarter, 
making them ideal for schema caching to reduce token costs.

PDF DETAILS:
- File: Q3-2026-Financial-Report.pdf
- Location: /absolute/path/to/input/Q3-2026-Financial-Report.pdf
- Format: 12-page financial statement with 5 sections
- Previous extractions: Q1-2026, Q2-2026 (same format)
- Expected output: Excel with sheets [Income, Expenses, Balance, Ratios]

GOALS:
1. Extract current quarter PDF using cached schema (minimize tokens)
2. Verify extracted data matches source PDF
3. Export Excel to PostgreSQL accounting_reports table
4. Log all activity and token usage

REQUIREMENTS:
- Type safety: Decimal for all currency, date for all dates
- Error handling: Graceful failure with notification
- Logging: Record extraction mode (new/known), tokens, export status
- Documentation: Update extraction log with quarterly results

DELIVERABLES:
1. Extracted Excel: out/Q3-2026-Financial-Report.xlsx
2. Database records: 4 rows in accounting_reports table
3. Token log: cache/token_log.json with new entry
4. Status notification: Email summary to finance@company.com

Please:
1. Check cache for existing schema (Q1/Q2 extracts)
2. If cached: extract using known format (~900 tokens)
3. If not cached: build new schema (~6400 tokens)
4. Validate extraction (spot-check 3 rows)
5. Export to PostgreSQL
6. Send success notification
7. Report token usage and cost savings

Timeline: I need this done in the next extraction cycle (today)
```

---

## Document Metadata

**Created:** 2026-07-01  
**Purpose:** Reusable prompt templates for PDF-to-Excel project  
**Audience:** Developers, data analysts, project managers  
**Version:** 1.0  
**Related:** PDF-to-Excel-Project-Documentation.md

---

**END OF PROMPT TEMPLATES**
