# PDF-to-Excel Project - Complete Documentation

**Project Name:** PDF-to-Excel Document Extraction & Conversion  
**Version:** 2.0 (Agent-based extraction)  
**Last Updated:** 2026-06-30  
**User:** divya.mullaguri@gmail.com

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture & Design](#architecture--design)
3. [Complete Workflow](#complete-workflow)
4. [Claude Tools & Agents Used](#claude-tools--agents-used)
5. [System Architecture Diagram](#system-architecture-diagram)
6. [Process Flow Diagrams](#process-flow-diagrams)
7. [File Structure](#file-structure)
8. [Key Components](#key-components)
9. [Helper Scripts](#helper-scripts)
10. [Token Optimization Strategy](#token-optimization-strategy)
11. [Coding Conventions](#coding-conventions)
12. [Adding New PDF Sources](#adding-new-pdf-sources)

---

## Project Overview

### What Does This Project Do?

This project is an **intelligent PDF extraction system** that:

1. **Reads unstructured PDFs** (text-based, not scanned images)
2. **Extracts structured data** (tables, financial statements, lists)
3. **Converts to Excel** with proper formatting (headers, freezing, styling)
4. **Optimizes token usage** through intelligent caching and schema reuse

### Key Innovation: Schema Caching

Instead of re-analyzing every PDF from scratch:
- **First occurrence of a format** (e.g., "Annual Report 2024"): Full analysis → template saved (~6-15k tokens)
- **Subsequent files** (e.g., "Annual Report 2025"): Reuse template → extract only (~900-3k tokens)
- **5-10x cost reduction** on repeated formats

### Tech Stack

| Component | Purpose |
|-----------|---------|
| **Python 3.11+** | Core language |
| **pdfplumber** | PDF text extraction & table parsing |
| **openpyxl** | Excel workbook creation & formatting |
| **pytest** | Testing framework |
| **Claude Code** | AI-powered PDF analysis & extraction |

### Deployment Model

- **No API keys required** — extraction happens via Claude Code CLI/VSCode extension
- **No cloud calls** (for primary workflow) — agent runs locally in Claude Code
- **Batch processing** — drop PDFs in `input/` folder, run `/extract-pdf`

---

## Architecture & Design

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    USER LAYER                            │
│  Drop PDFs → /extract-pdf (Claude Code command)         │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│                 CLAUDE CODE LAYER                        │
│ ┌───────────────────────────────────────────────────┐   │
│ │ /extract-pdf Command (CLI)                       │   │
│ │ • Resolves input PDFs                            │   │
│ │ • Spawns pdf-extractor agent per file            │   │
│ │ • Orchestrates helper scripts                    │   │
│ └───────────────────────────────────────────────────┘   │
└────────────────┬────────────────────────────────────────┘
                 │
        ┌────────┼────────┐
        ▼        ▼        ▼
   ┌────────┬────────┬────────┐
   │ Agent  │ Script │ Script │
   │ Layer  │ Layer  │ Layer  │
   └────────┴────────┴────────┘
        │        │        │
        ▼        ▼        ▼
┌───────────────────────────────────────────────────────┐
│              PROCESSING LAYER                         │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐   │
│ │ pdf-extractor│ │ write_excel  │ │ archive_pdf  │   │
│ │   Agent      │ │   Script     │ │   Script     │   │
│ └──────────────┘ └──────────────┘ └──────────────┘   │
│        ▲                  │               │           │
│        │                  ▼               ▼           │
│        │         ┌─────────────────┐   ┌──────────┐  │
│        └─────────│ log_token.py    │   │ cache/   │  │
│                  │    Script       │   │ archive  │  │
│                  └─────────────────┘   └──────────┘  │
└───────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│                   DATA LAYER                            │
│  input/ → cache/ → out/ (Excel files & schema cache)   │
└─────────────────────────────────────────────────────────┘
```

### Design Principles

1. **Agent-First**: PDF analysis done by Claude agents, not hardcoded logic
2. **Schema Caching**: Store extracted structure for token savings
3. **Modular Scripts**: Each step (Excel writing, archiving, logging) is independent
4. **Immutable Models**: Dataclasses are frozen for data integrity
5. **Type Safety**: Strict types (Decimal for money, date for dates, never float/str)

---

## Complete Workflow

### Workflow Diagram: User Extraction (Primary Path)

```
User drops PDF in input/
        │
        ▼
    /extract-pdf
        │
        ├─ Input Validation
        │  • Find all *.pdf files in input/
        │  • Skip input/Archive/ folder
        │  ✓ List to process: [file1.pdf, file2.pdf, ...]
        │
        ├─ For each PDF:
        │  │
        │  ├─ [1] pdf-extractor Agent
        │  │   Input:  pdfPath, cacheDir, pdfName, tokenLogPath
        │  │   │
        │  │   ├─ Read first 3 pages → fingerprint PDF
        │  │   │  (title, headings, table columns)
        │  │   │
        │  │   ├─ Search cache/ for matching template
        │  │   │  └─ Match criteria: 2+ of (title, headings, columns)
        │  │   │
        │  │   ├─ Path A: KNOWN FORMAT
        │  │   │  └─ Remap pages (TOC search in current PDF)
        │  │   │  └─ Extract only target pages
        │  │   │  └─ Mode: "known"
        │  │   │
        │  │   ├─ Path B: NEW FORMAT
        │  │   │  └─ Read full PDF
        │  │   │  └─ Build & save schema template
        │  │   │  └─ Extract data
        │  │   │  └─ Mode: "new"
        │  │   │
        │  │   └─ Output: JSON object + METADATA line
        │  │      { "Sheet1": [...], "Sheet2": [...] }
        │  │      METADATA: mode=known template=... pages=N rows=M
        │  │
        │  ├─ [2] write_excel.py Script
        │  │   Input:  temp JSON file path, output Excel path
        │  │   │
        │  │   ├─ Load JSON (extracted data)
        │  │   ├─ Create Workbook
        │  │   ├─ For each sheet:
        │  │   │  ├─ Add header row (bold, blue fill, white text)
        │  │   │  ├─ Add data rows
        │  │   │  ├─ Freeze panes at row 2
        │  │   │  └─ Auto-fit column widths
        │  │   └─ Save to out/<pdf_stem>.xlsx
        │  │
        │  ├─ [3] archive_pdf.py Script
        │  │   Input:  absolute PDF path
        │  │   │
        │  │   ├─ Move to input/Archive/
        │  │   └─ Rename: <stem>_Archive.pdf
        │  │
        │  └─ [4] log_token.py Script
        │      Input:  pdf_name, mode, pages, rows, tokens
        │      │
        │      ├─ Append to cache/token_log.json
        │      └─ Record: { timestamp, pdf_name, mode, pages, rows, tokens }
        │
        ├─ After all PDFs:
        │  └─ Read cache/token_log.json
        │  └─ Print summary table
        │
        └─ Done
           ✓ out/Annual Report 2024.xlsx [known | ~900 tokens]
           ✓ out/Annual Report 2023.xlsx [new | ~6,400 tokens]
```

### Workflow Diagram: New Source Onboarding (/add-pdf-source)

```
User runs: /add-pdf-source
        │
        ├─ [1] Gather Inputs
        │   ├─ sourceId (validate: ^[a-z][a-z0-9_]*$)
        │   ├─ Sample PDF path
        │   ├─ Domain context (e.g., "vendor invoices")
        │   └─ Desired Excel layout (optional)
        │
        ├─ [2] Validate Inputs
        │   ├─ sourceId not in registry
        │   ├─ PDF file exists & readable
        │   └─ Copy to tests/fixtures/<sourceId>.pdf
        │
        ├─ [3] pdf-analyst Agent ⭐
        │   Input:  pdfPath, sourceId, domainContext
        │   │
        │   ├─ Read full PDF
        │   ├─ Detect: text-based vs scanned
        │   ├─ Map regions (header, body, footer with BBox)
        │   ├─ Inventory fields (anchor, type, example)
        │   ├─ Inventory tables (columns, row detection, table_settings)
        │   ├─ Propose Excel layout
        │   ├─ Recommend extraction strategy per region
        │   └─ Flag edge cases
        │   
        │   Output: Markdown analysis document
        │   
        │   ⏸ User reviews and confirms → proceed or stop
        │
        ├─ [4] extractor-builder Agent ⭐
        │   Input:  sourceId, analysis, pdfPath
        │   │
        │   ├─ Generate: src/pdf_to_excel/<sourceId>/
        │   │  ├─ models.py (frozen dataclasses)
        │   │  ├─ regions.py (constants: BBOX, TABLE_SETTINGS, regexes)
        │   │  ├─ extractor.py (main Extractor class)
        │   │  └─ __init__.py (exports)
        │   │
        │   ├─ Patch: src/pdf_to_excel/registry.py
        │   │  └─ Add sourceId entry
        │   │
        │   └─ Output: 5 files created/updated
        │
        ├─ [5] excel-writer-builder Agent ⭐
        │   Input:  sourceId, analysis, proposed layout
        │   │
        │   ├─ Generate: src/pdf_to_excel/<sourceId>/excel_writer.py
        │   │  ├─ Header styling (font, fill color)
        │   │  ├─ Column widths
        │   │  ├─ Freeze panes
        │   │  ├─ Number/date/currency formats
        │   │  └─ Sheet-specific customizations
        │   │
        │   └─ Output: 1 file created
        │
        ├─ [6] test-builder Agent ⭐
        │   Input:  sourceId, extractor code, sample PDF
        │   │
        │   ├─ Generate: tests/test_<sourceId>_extractor.py
        │   │  ├─ Golden file extraction test
        │   │  ├─ Field-level assertions
        │   │  ├─ Edge case tests
        │   │  └─ Compare against expected .xlsx
        │   │
        │   └─ Output: 1 test file created
        │
        ├─ [7] extractor-auditor Agent ⭐
        │   Input:  generated code, tests, sample PDF
        │   │
        │   ├─ Run 20-point quality checklist:
        │   │  • Dataclass frozen? Type safety? Encoding?
        │   │  • Regex patterns compile? Table settings valid?
        │   │  • Models use Decimal/date? Hardcoded paths?
        │   │  • Test coverage? Golden file match?
        │   │  └─ ... (20 items)
        │   │
        │   ├─ Report: PASS ✓ or FAIL ✗ with file:line evidence
        │   │
        │   └─ ⏸ Stop if any FAIL — fix then re-audit
        │
        ├─ [8] Run Tests
        │   └─ pytest tests/test_<sourceId>_extractor.py -v
        │
        ├─ [9] CLI End-to-End Test
        │   └─ python -m pdf_to_excel <sourceId> tests/fixtures/<sourceId>.pdf out.xlsx
        │      ✓ Confirm out.xlsx exists & parses
        │
        ├─ [10] Manual Verification Checklist
        │   ├─ Open out.xlsx in Excel
        │   ├─ Spot-check 3 random rows vs PDF
        │   ├─ Verify header styling, column widths, freeze panes
        │   ├─ Verify number/date/currency formats
        │   └─ Sign off ✓
        │
        └─ Done
           ✓ New source registered & tested
```

---

## Claude Tools & Agents Used

### Command-Level Tools (User-Invoked via / Prefix)

| Command | Purpose | Agent/Script | Token Cost |
|---------|---------|--------------|------------|
| **`/extract-pdf`** | Extract data from PDFs in `input/` | pdf-extractor agent + 3 helper scripts | ~900-15k per file |
| **`/show-token-log`** | Display token usage summary | Display utility | ~0 (local file read) |
| **`/add-pdf-source`** | Onboard new PDF format | 5-stage agent pipeline | ~30-50k total |
| **`/analyze-pdf`** | Analyze PDF layout only | pdf-analyst agent | ~10-20k |
| **`/gen-extractor`** | Generate extractor code | extractor-builder + excel-writer-builder | ~15-25k |
| **`/gen-tests`** | Generate test suite | test-builder agent | ~8-12k |
| **`/audit-extractor`** | Audit generated code | extractor-auditor agent | ~5-8k |

### Agent Tools (Spawned Internally)

#### 1. **pdf-extractor Agent** (Primary Extraction)

**Model:** Claude Sonnet  
**Available Tools:** Read, Glob, Grep, Write  
**Tokens:** 900-15,000 per file (depends on format: new vs known)

**What It Does:**
- Fingerprints PDF (first 3 pages) to identify format
- Searches cache for matching template
- If **known format**: Remaps pages (via TOC) and extracts only target pages
- If **new format**: Reads full PDF, builds schema, saves template, extracts data
- Returns JSON: `{ "Sheet1": [{col: val}, ...], ... }`
- Appends metadata: `METADATA: mode=known|new template=... pages=N rows=M`

**Key Optimization:** The fingerprinting + template matching is the core of the token-saving strategy.

---

#### 2. **pdf-analyst Agent** (Layout Analysis)

**Model:** Claude Sonnet  
**Available Tools:** Read, Glob, Grep  
**Tokens:** 10-20k (reads full PDF + existing code)

**What It Does:**
- Reads sample PDF completely
- Detects: text-based or scanned (image-only)
- Maps page regions with bounding boxes
- Inventories fields (anchor method, type, example)
- Inventories tables (columns, row detection, pdfplumber settings)
- Proposes Excel layout (sheet names, columns, formats)
- Recommends extraction strategy (regex, tables, crops)
- Flags edge cases (multi-line cells, missing fields, currency symbols)

**Output:** Markdown analysis document (no code)

---

#### 3. **extractor-builder Agent** (Code Generation - Extraction)

**Model:** Claude Sonnet  
**Available Tools:** Read, Write, Edit, Glob, Grep, Bash  
**Tokens:** 8-15k

**What It Does:**
- Reads analyst output and project conventions
- Generates `src/pdf_to_excel/<sourceId>/`:
  - `models.py` — frozen dataclasses (Invoice, LineItem, etc.)
  - `regions.py` — constants (BBOX, TABLE_SETTINGS, regex patterns)
  - `extractor.py` — main Extractor class (inherits from base.Extractor)
  - `__init__.py` — module exports
- Patches `registry.py` to register new source
- Follows all coding conventions (no print, pathlib paths, Decimal types, etc.)

---

#### 4. **excel-writer-builder Agent** (Code Generation - Formatting)

**Model:** Claude Sonnet  
**Available Tools:** Read, Write, Edit, Glob, Grep, Bash  
**Tokens:** 4-8k

**What It Does:**
- Reads analyst's proposed Excel layout
- Generates `src/pdf_to_excel/<sourceId>/excel_writer.py`:
  - Header styling (font, color, alignment)
  - Column widths per sheet
  - Freeze panes positioning
  - Number/date/currency formatting
  - Source-specific customizations
- Uses openpyxl API for formatting

---

#### 5. **test-builder Agent** (Code Generation - Testing)

**Model:** Claude Sonnet  
**Available Tools:** Read, Write, Edit, Glob, Grep, Bash  
**Tokens:** 8-12k

**What It Does:**
- Reads generated extractor code
- Generates `tests/test_<sourceId>_extractor.py`:
  - Golden file extraction test (fixture PDF → expected .xlsx)
  - Field-level assertions (type checks, value ranges)
  - Edge case tests (missing fields, multi-page tables)
  - Regression tests (ensure formatting consistency)
- Tests include comparison against golden .xlsx file

---

#### 6. **extractor-auditor Agent** (Quality Assurance)

**Model:** Claude Sonnet  
**Available Tools:** Read, Glob, Grep, Bash  
**Tokens:** 5-8k

**What It Does:**
- Runs 20-point quality checklist on generated code:
  1. Dataclasses frozen? ✓
  2. All types specified? ✓
  3. No hardcoded paths? ✓
  4. Regex patterns valid? ✓
  5. TABLE_SETTINGS for pdfplumber? ✓
  6. Models use Decimal (not float) for money? ✓
  7. Models use date/datetime (not str)? ✓
  8. PDF read in `with` block? ✓
  9. No bare `except:`? ✓
  10. No `print()` in src/? ✓
  11. ... (10 more checks)

- Reports: **PASS ✓** or **FAIL ✗** (with file:line evidence)
- Does NOT modify code — read-only audit

---

### Helper Scripts (Python 3.11+)

#### **write_excel.py**

**Purpose:** Convert extracted JSON to formatted Excel workbook  
**Called by:** /extract-pdf (after pdf-extractor agent)  
**Input:** JSON file path, output .xlsx path  
**Output:** Excel file with:
- Header row (bold, light blue `#2E75B6`, white text, centered)
- Frozen panes at row 2
- Auto-fit column widths (max 60 chars)
- One sheet per data source

**Lines:** ~68 (uses openpyxl)

---

#### **log_token.py**

**Purpose:** Record token usage to cache/token_log.json  
**Called by:** /extract-pdf (after extraction)  
**Input:** pdf_name, mode (new|known), pages_read, rows_extracted, estimated_tokens  
**Output:** Appends JSON record to cache/token_log.json:
```json
{
  "timestamp": "2026-06-30T10:02:00",
  "pdf_name": "Annual Report 2024.pdf",
  "mode": "new",
  "pages_read": 8,
  "rows_extracted": 142,
  "estimated_tokens": 6400
}
```

**Lines:** ~75

---

#### **archive_pdf.py**

**Purpose:** Move processed PDFs to input/Archive/  
**Called by:** /extract-pdf (after successful extraction)  
**Input:** Absolute PDF path  
**Output:** PDF moved to `input/Archive/<stem>_Archive.pdf`

**Lines:** ~26

---

## System Architecture Diagram

### 3-Tier Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ TIER 1: USER INTERFACE LAYER                                │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  User Interaction Methods:                                  │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ VSCode Extension │  │ Claude Code CLI  │                │
│  │ (IDE built-in)   │  │ (Terminal)       │                │
│  └────────┬─────────┘  └────────┬─────────┘                │
│           └───────────┬─────────┘                            │
│                       ▼                                      │
│         ┌──────────────────────────┐                        │
│         │ /extract-pdf             │ (main workflow)        │
│         │ /add-pdf-source          │ (onboarding)           │
│         │ /show-token-log          │ (reporting)            │
│         │ /analyze-pdf             │ (analysis only)        │
│         └──────────────────────────┘                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ TIER 2: ORCHESTRATION LAYER (Claude Code)                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Command Handlers (.claude/commands/):                      │
│  ┌────────────────────────────────────────────────────┐    │
│  │ extract-pdf.md                                     │    │
│  │ • Parse CLI args (path or scan input/)            │    │
│  │ • Validate PDF files                              │    │
│  │ • Loop: spawn pdf-extractor agent per file       │    │
│  │ • Call helper scripts in sequence                 │    │
│  │ • Aggregate results & print summary              │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  Skill Handlers (.claude/commands/):                        │
│  ├─ add-pdf-source.md (5-stage pipeline)                   │
│  ├─ analyze-pdf.md (agent spawner)                         │
│  ├─ gen-extractor.md (agent spawner)                       │
│  ├─ gen-tests.md (agent spawner)                           │
│  ├─ audit-extractor.md (agent spawner)                     │
│  └─ show-token-log.md (data display)                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
┌──────────────┐  ┌────────────┐  ┌──────────────┐
│ Agent Layer  │  │ Bash Layer │  │ Script Layer │
│              │  │            │  │              │
└──────────────┘  └────────────┘  └──────────────┘
         │               │               │
┌────────┴───┬───────────┼────┬──────────┴────────┐
│            │           │    │                   │
▼            ▼           ▼    ▼                   ▼
┌──────────────────────────────────────────────────────────────┐
│ TIER 3: PROCESSING LAYER                                    │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  Agents (.claude/agents/):                                  │
│  ┌─────────────────┐  ┌────────────────────┐               │
│  │ pdf-extractor   │  │ pdf-analyst        │               │
│  │ (Sonnet)        │  │ (Sonnet)           │               │
│  │ 900-15k tokens  │  │ 10-20k tokens      │               │
│  └─────────────────┘  └────────────────────┘               │
│  ┌────────────────────────────────────────────────┐         │
│  │ Code Generation Agents (Sonnet) — called by:  │         │
│  │ • extractor-builder (4-8k tokens)             │         │
│  │ • excel-writer-builder (4-8k tokens)          │         │
│  │ • test-builder (8-12k tokens)                 │         │
│  │ • extractor-auditor (5-8k tokens)             │         │
│  └────────────────────────────────────────────────┘         │
│                                                              │
│  Helper Scripts (Python):                                   │
│  ┌─────────────────┐ ┌──────────────┐ ┌──────────────┐    │
│  │ write_excel.py  │ │ log_token.py │ │archive_pdf.py│    │
│  │ (openpyxl)      │ │ (JSON log)   │ │ (file move) │    │
│  └─────────────────┘ └──────────────┘ └──────────────┘    │
│                                                              │
│  Bash Utilities:                                            │
│  • File I/O, process orchestration                         │
│                                                              │
└──────────────────────────────────────────────────────────────┘
                         │
                    ┌────┴────┐
                    ▼         ▼
┌─────────────────────────────────────────────────────────────┐
│ TIER 4: DATA LAYER (File System)                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Directories:                                               │
│  ┌────────────────┐ ┌──────────────┐ ┌────────────────┐   │
│  │ input/         │ │ out/         │ │ cache/         │   │
│  │ • *.pdf        │ │ • *.xlsx     │ │ • *.json       │   │
│  │ • Archive/     │ │ (formatted)  │ │ (templates)    │   │
│  │ (processed)    │ │              │ │ • token_log.json   │
│  └────────────────┘ └──────────────┘ └────────────────┘   │
│                                                              │
│  Legacy Source Modules:                                     │
│  src/pdf_to_excel/<sourceId>/                              │
│  ├─ models.py (dataclasses)                                │
│  ├─ regions.py (constants)                                 │
│  ├─ extractor.py (main logic)                              │
│  ├─ excel_writer.py (formatting)                           │
│  ├─ __init__.py (exports)                                  │
│  └─ tests/test_<sourceId>_extractor.py                    │
│                                                              │
│  Project Config:                                            │
│  ├─ .claude/commands/ (Claude Code skills)                │
│  ├─ .claude/agents/ (Claude Code agents)                  │
│  ├─ CLAUDE.md (project instructions)                       │
│  └─ registry.py (source registration)                      │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow Diagram

```
PDF Input                Query Cache
  │                           │
  ├──────────────┬────────────┤
  │              │            │
  ▼              ▼            ▼
┌─────────────────────────────────────────┐
│     pdf-extractor Agent                 │
│                                         │
│  [Fingerprinting]                       │
│  First 3 pages → extract metadata       │
│      ↓                                  │
│  [Template Matching]                    │
│  Compare fingerprint with cache         │
│      ↓                ↓                 │
│    KNOWN          NEW                   │
│    FORMAT         FORMAT                │
│      │               │                  │
│      ▼               ▼                  │
│   [Page       [Full PDF Read]           │
│    Remap]     [Analysis]                │
│      │        [Schema Build]            │
│      │             │                    │
│      └──────┬──────┘                    │
│             ▼                           │
│     [Data Extraction]                   │
│     Parse tables/fields                 │
│             │                           │
│             ▼                           │
│       JSON Output + Metadata            │
└─────────────────────────────────────────┘
  │            │           │
  ├────────────┼───────────┤
  ▼            ▼           ▼
Temp JSON  Template   Token Count
  │         Cache        │
  │         (saved)      │
  ▼                      ▼
write_excel.py      log_token.py
  │                     │
  ▼                     ▼
Excel File ✓      Token Log ✓
out/         cache/token_log.json
  │
  └─ (PDF archived via archive_pdf.py)

FINAL STATE:
• input/Archive/file_Archive.pdf ✓
• out/file.xlsx ✓
• cache/template.json ✓
• cache/token_log.json ✓
```

---

## Process Flow Diagrams

### Flow 1: Single PDF Extraction (Step-by-Step)

```
[User: /extract-pdf input/Annual_Report_2024.pdf]
                │
                ▼
        ┌───────────────────┐
        │ PDF FINGERPRINT   │
        ├───────────────────┤
        │ Read: pages 1-3   │
        │ Extract:          │
        │ • title           │
        │ • key_headings    │
        │ • table_columns   │
        │                   │
        │ Fingerprint:      │
        │ {                 │
        │  "title":         │
        │   "Global Fund... │
        │  "key_headings":  │
        │   ["Financial..., │
        │    "Revenue...    │
        │  "first_table...: │
        │   ["Line Item...  │
        │ }                 │
        └───────────────────┘
                │
                ▼
        ┌───────────────────────────┐
        │ TEMPLATE MATCHING         │
        ├───────────────────────────┤
        │ Glob: cache/*.json        │
        │ For each template:        │
        │  • read template.json     │
        │  • compare fingerprints   │
        │  • count matches (2+)     │
        │  └─ title match?          │
        │  └─ headings overlap?     │
        │  └─ columns overlap?      │
        │                           │
        │ ❓ Match found?           │
        └───────────────────────────┘
              YES │    NO
                  │     │
        ┌─────────▼──────▼────────────────┐
        │                                  │
        │ KNOWN FORMAT     │  NEW FORMAT   │
        │                  │               │
        │ ┌─────────────┐  │  ┌──────────┐│
        │ │ Page Remap  │  │  │Full Read ││
        │ │             │  │  │          ││
        │ │ Read 1-5    │  │  │Read all  ││
        │ │ Find TOC    │  │  │pages     ││
        │ │ Remap sheet │  │  │          ││
        │ │ pages       │  │  │Analyze:  ││
        │ └─────────────┘  │  │• Regions ││
        │                  │  │• Fields  ││
        │ ┌─────────────┐  │  │• Tables  ││
        │ │ Extract     │  │  │• Formats ││
        │ │ Only target │  │  │          ││
        │ │ pages       │  │  │Build &   ││
        │ │ (9 pages)   │  │  │Save:     ││
        │ │             │  │  │template  ││
        │ │ Mode:       │  │  │.json     ││
        │ │ "known"     │  │  │          ││
        │ │ Tokens: ~900│  │  │Extract:  ││
        │ │             │  │  │All data  ││
        │ │             │  │  │          ││
        │ │             │  │  │Mode:     ││
        │ │             │  │  │"new"     ││
        │ │             │  │  │Tokens:   ││
        │ │             │  │  │~6,400    ││
        │ └─────────────┘  │  └──────────┘│
        │                  │               │
        └──────────────────┬───────────────┘
                           │
                ┌──────────▼──────────┐
                │  DATA EXTRACTION    │
                ├─────────────────────┤
                │ Parse tables/fields │
                │ Build row dicts:    │
                │ [                   │
                │  {"Label":"Rev...", │
                │   "2024": 1234,    │
                │   "2023": 5678}    │
                │ ]                   │
                │                     │
                │ Return JSON:        │
                │ {                   │
                │  "Sheet1": [rows],  │
                │  "Sheet2": [rows]   │
                │ }                   │
                │                     │
                │ + METADATA line     │
                └─────────────────────┘
                        │
                ┌───────▼────────┐
                │   JSON OUTPUT  │
                │ (temp file)    │
                └───────┬────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
    write_excel  log_token.py   archive_pdf.py
        │               │               │
        ├──────┬────────┼──────┬────────┤
        │      │        │      │        │
        ▼      ▼        ▼      ▼        ▼
    Excel  Token  Archive  Clean  Done
    ✓      ✓       ✓        ✓      ✓

    Final State:
    ✓ out/Annual_Report_2024.xlsx
    ✓ input/Archive/Annual_Report_2024_Archive.pdf
    ✓ cache/token_log.json (new entry)
    ✓ cache/global_fund_annual_financial_report.json (if new)
```

### Flow 2: Batch Processing (/extract-pdf with no args)

```
[User: /extract-pdf]
        │
        ▼
┌─────────────────────┐
│ Scan input/ folder  │
├─────────────────────┤
│ Files found:        │
│ 1. Report_2024.pdf  │
│ 2. Report_2023.pdf  │
│ 3. Statement.pdf    │
│ 4. Proxy.pdf        │
└─────────────────────┘
        │
        ├─ Process #1: Report_2024.pdf
        │   ├─ pdf-extractor [new format] → 6.4k tokens
        │   ├─ write_excel.py ✓
        │   ├─ log_token.py ✓
        │   └─ archive_pdf.py ✓
        │
        ├─ Process #2: Report_2023.pdf
        │   ├─ pdf-extractor [known format] → 0.9k tokens ✨ (cached!)
        │   ├─ write_excel.py ✓
        │   ├─ log_token.py ✓
        │   └─ archive_pdf.py ✓
        │
        ├─ Process #3: Statement.pdf
        │   ├─ pdf-extractor [new format] → 5.2k tokens
        │   ├─ write_excel.py ✓
        │   ├─ log_token.py ✓
        │   └─ archive_pdf.py ✓
        │
        ├─ Process #4: Proxy.pdf
        │   ├─ pdf-extractor [new format] → 7.1k tokens
        │   ├─ write_excel.py ✓
        │   ├─ log_token.py ✓
        │   └─ archive_pdf.py ✓
        │
        ▼
    ┌──────────────────────────────────────┐
    │   SUMMARY TABLE (from token_log)     │
    ├──────────────────────────────────────┤
    │ File              Mode   Pages Rows │
    │ ────────────────────────────────── │
    │ Report_2024.pdf   new    8     142 │
    │ Report_2023.pdf   known  3     142 │ ← 5x cheaper!
    │ Statement.pdf     new    12    310 │
    │ Proxy.pdf         new    14    285 │
    │ ────────────────────────────────── │
    │ Total:            ~19.6k tokens    │
    │ (Without cache:   ~26.8k tokens)   │
    │ Savings: ~26%                      │
    └──────────────────────────────────────┘
        │
        ▼
    ✓ All PDFs processed
    ✓ 4 Excel files in out/
    ✓ 4 PDFs archived
    ✓ Token log updated
```

### Flow 3: Onboarding New Source (/add-pdf-source)

```
[User: /add-pdf-source]
        │
        ▼
[1] Gather Inputs
    sourceId: "vendor_invoices" ✓
    PDF: path/to/sample.pdf ✓
    Copy → tests/fixtures/vendor_invoices.pdf ✓
        │
        ▼
[2] pdf-analyst Agent
    Input: pdfPath, sourceId, domainContext
    Output: Markdown analysis (7 sections)
    ┌──────────────────────────────────┐
    │ 1. File Overview                 │
    │ 2. Region Map (with BBox)        │
    │ 3. Field Inventory               │
    │ 4. Table Inventory               │
    │ 5. Proposed Excel Layout         │
    │ 6. Per-Region Strategy           │
    │ 7. Edge Cases & Warnings         │
    └──────────────────────────────────┘
    
    ⏸ [User reviews & confirms]
        │
        ▼
[3] extractor-builder Agent
    Generates:
    ├─ models.py (3 frozen dataclasses)
    ├─ regions.py (constants & regexes)
    ├─ extractor.py (main logic)
    ├─ __init__.py (exports)
    └─ Patches registry.py
        │
        ▼
[4] excel-writer-builder Agent
    Generates:
    └─ excel_writer.py (styling & formats)
        │
        ▼
[5] test-builder Agent
    Generates:
    └─ tests/test_vendor_invoices_extractor.py
        │
        ▼
[6] extractor-auditor Agent
    Checks 20 quality items
    ├─ Dataclass frozen? ✓
    ├─ Types specified? ✓
    ├─ No hardcoded paths? ✓
    ├─ Regex patterns? ✓
    ├─ TABLE_SETTINGS? ✓
    ├─ Decimal for money? ✓
    ├─ date for dates? ✓
    ├─ with block? ✓
    ├─ No bare except? ✓
    ├─ No print()? ✓
    └─ ... (10 more)
    
    All PASS ✓
        │
        ▼
[7] Run Tests
    pytest tests/test_vendor_invoices_extractor.py -v
    ✓ All tests pass
        │
        ▼
[8] CLI End-to-End
    python -m pdf_to_excel vendor_invoices \
      tests/fixtures/vendor_invoices.pdf out.xlsx
    ✓ out.xlsx created & valid
        │
        ▼
[9] Manual Verification
    ┌──────────────────────┐
    │ Excel Verification   │
    ├──────────────────────┤
    │ ✓ Headers bold/blue  │
    │ ✓ 3 rows spot-checked│
    │ ✓ Freeze panes OK    │
    │ ✓ Formats correct    │
    └──────────────────────┘
        │
        ▼
    ✓ New source ready for production
```

---

## File Structure

```
pdf-to-excel/
│
├─ 📂 input/                              # User drops PDFs here
│  ├─ Annual_Report_2024.pdf
│  ├─ Annual_Report_2023.pdf
│  └─ 📂 Archive/                        # Auto-populated by /extract-pdf
│     ├─ Annual_Report_2024_Archive.pdf
│     └─ Annual_Report_2023_Archive.pdf
│
├─ 📂 out/                                # Excel output (auto-created)
│  ├─ Annual_Report_2024.xlsx
│  └─ Annual_Report_2023.xlsx
│
├─ 📂 cache/                              # Schema cache + token log
│  ├─ global_fund_annual_financial_report.json  # Template (format 1)
│  ├─ vendor_invoices.json                       # Template (format 2)
│  └─ token_log.json                             # Usage history
│
├─ 📂 src/pdf_to_excel/                  # Legacy pdfplumber pipeline
│  │
│  ├─ __init__.py
│  ├─ __main__.py                         # CLI entry point (python -m pdf_to_excel)
│  ├─ base.py                             # Extractor ABC, ExtractedData dataclass
│  ├─ registry.py                         # Source registry (dict of sourceId → Extractor class)
│  │
│  └─ 📂 vendor_invoices/                # One source example
│     ├─ __init__.py                      # Exports Extractor
│     ├─ models.py                        # @dataclass(frozen=True) Invoice, LineItem
│     ├─ regions.py                       # Constants: PAGE_HEADER_BBOX, TABLE_SETTINGS, regexes
│     ├─ extractor.py                     # Main Extractor class (extract method)
│     └─ excel_writer.py                  # Formatting logic (style, widths, formats)
│  │
│  ├─ 📂 global_fund/                    # Another source example
│  │  └─ (same structure as vendor_invoices)
│  │
│  └─ 📂 pdfs_10k/                       # Yet another source
│     └─ (same structure as vendor_invoices)
│
├─ 📂 tests/
│  ├─ fixtures/
│  │  ├─ vendor_invoices.pdf              # Sample PDF for testing
│  │  ├─ vendor_invoices.xlsx             # Golden file (expected output)
│  │  └─ global_fund.pdf                  # Another sample
│  │
│  ├─ test_vendor_invoices_extractor.py   # Tests for vendor_invoices source
│  ├─ test_global_fund_extractor.py       # Tests for global_fund source
│  └─ conftest.py                         # Pytest fixtures (if any)
│
├─ 📂 .claude/                            # Claude Code configuration
│  │
│  ├─ 📂 agents/                          # Agent definitions
│  │  ├─ pdf-extractor.md                 # Extraction agent (primary workflow)
│  │  ├─ pdf-analyst.md                   # Layout analysis agent
│  │  ├─ extractor-builder.md             # Code generation agent (legacy)
│  │  ├─ excel-writer-builder.md          # Excel formatting code generation
│  │  ├─ test-builder.md                  # Test code generation
│  │  └─ extractor-auditor.md             # Quality assurance agent
│  │
│  ├─ 📂 commands/                        # CLI command handlers
│  │  ├─ extract-pdf.md                   # /extract-pdf skill
│  │  ├─ add-pdf-source.md                # /add-pdf-source skill
│  │  ├─ analyze-pdf.md                   # /analyze-pdf skill
│  │  ├─ gen-extractor.md                 # /gen-extractor skill
│  │  ├─ gen-tests.md                     # /gen-tests skill
│  │  ├─ audit-extractor.md               # /audit-extractor skill
│  │  └─ show-token-log.md                # /show-token-log skill
│  │
│  └─ settings.json                       # VSCode extension settings (if any)
│
├─ 📄 CLAUDE.md                           # Project guide (this is what you're reading)
│
├─ 📄 write_excel.py                      # Helper: convert JSON → Excel
├─ 📄 log_token.py                        # Helper: append to token_log.json
├─ 📄 archive_pdf.py                      # Helper: move processed PDFs
│
├─ 📄 requirements.txt                    # Dependencies (pdfplumber, openpyxl, pytest)
├─ 📄 .gitignore                          # Git ignore rules
└─ 📄 README.md                           # Project README (if any)
```

### Key Files at a Glance

| File | Lines | Purpose |
|------|-------|---------|
| **src/pdf_to_excel/base.py** | ~100 | Extractor ABC class, ExtractedData dataclass |
| **src/pdf_to_excel/registry.py** | ~50 | Source registration (sourceId → Extractor) |
| **src/pdf_to_excel/__main__.py** | ~80 | CLI entry point (`python -m pdf_to_excel`) |
| **write_excel.py** | ~68 | JSON → Excel conversion (openpyxl) |
| **log_token.py** | ~75 | Token usage logging to JSON |
| **archive_pdf.py** | ~26 | PDF archival utility |
| **.claude/agents/pdf-extractor.md** | ~140 | PDF fingerprinting & extraction logic |
| **.claude/agents/pdf-analyst.md** | ~100 | Layout analysis (input to code generators) |
| **.claude/commands/extract-pdf.md** | ~80 | Extraction workflow orchestration |

---

## Key Components

### 1. Extractor Base Class (src/pdf_to_excel/base.py)

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class ExtractedData:
    """Container for extracted data."""
    sheet_name: str
    rows: list[dict]  # Each dict: {col_name: value, ...}

class Extractor(ABC):
    """Base class for all PDF extractors."""
    
    @abstractmethod
    def extract(self, pdf_path: Path) -> dict[str, list[dict]]:
        """
        Extract structured data from PDF.
        
        Returns: { "Sheet1": [{col: val, ...}, ...], ... }
        """
        pass
```

### 2. Registry System (src/pdf_to_excel/registry.py)

```python
# Maps sourceId → Extractor class
EXTRACTORS = {
    "vendor_invoices": VendorInvoicesExtractor,
    "global_fund": GlobalFundExtractor,
    "pdfs_10k": Pdfs10kExtractor,
}

def get_extractor(sourceId: str) -> Extractor:
    """Retrieve registered extractor by sourceId."""
    return EXTRACTORS[sourceId]()
```

### 3. Source Module Structure

Each source (`vendor_invoices/`) follows this pattern:

**models.py** — Data structures
```python
from dataclasses import dataclass
from decimal import Decimal
from datetime import date

@dataclass(frozen=True)
class Invoice:
    invoice_number: str
    invoice_date: date
    vendor: str
    total: Decimal

@dataclass(frozen=True)
class LineItem:
    invoice_number: str
    line_no: int
    sku: str
    description: str
    qty: int
    unit_price: Decimal
    line_total: Decimal
```

**regions.py** — Constants & patterns
```python
import re

# Bounding boxes (PDF points, origin = bottom-left)
PAGE_HEADER_BBOX = (50, 50, 550, 120)
TABLE_BODY_BBOX = (40, 130, 560, 700)

# pdfplumber table extraction settings
TABLE_SETTINGS = {
    "vertical_strategy": "lines",
    "horizontal_strategy": "lines",
    "explicit_vertical_lines": [],
    "explicit_horizontal_lines": [],
}

# Regex patterns for field extraction
RE_INVOICE_NUMBER = re.compile(r"Invoice\s*#:?\s*(\S+)")
RE_INVOICE_DATE = re.compile(r"Date:\s*(\d{2}/\d{2}/\d{4})")
RE_VENDOR = re.compile(r"Vendor:\s*(.+?)(?:\n|$)")
```

**extractor.py** — Main logic
```python
import pdfplumber
from pdf_to_excel.base import Extractor

class VendorInvoicesExtractor(Extractor):
    def extract(self, pdf_path: Path) -> dict[str, list[dict]]:
        invoices = []
        line_items = []
        
        with pdfplumber.open(pdf_path) as pdf:
            # Extract invoice header info
            page1 = pdf.pages[0]
            
            # Extract table
            tables = page1.extract_tables(settings=regions.TABLE_SETTINGS)
            # ... parse table into line_items
        
        return {
            "Invoices": invoices,
            "LineItems": line_items,
        }
```

**excel_writer.py** — Formatting
```python
from openpyxl.styles import Font, PatternFill

def format_workbook(workbook, data):
    for sheet_name, rows in data.items():
        ws = workbook[sheet_name]
        
        # Header row
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2E75B6")
        
        # Freeze panes
        ws.freeze_panes = "A2"
        
        # Column widths
        for i, col in enumerate(ws.columns, 1):
            max_len = max((len(str(c.value or "")) for c in col), default=8)
            ws.column_dimensions[get_column_letter(i)].width = min(max_len + 3, 60)
```

### 4. Helper Scripts

#### write_excel.py

Converts agent JSON output to formatted Excel:

```
Input:  { "Invoices": [{...}, ...], "LineItems": [{...}, ...] }
Output: Workbook with 2 sheets, styled headers, frozen panes

Usage:
  python write_excel.py extracted_data.json out/Invoices.xlsx
```

#### log_token.py

Records token usage for tracking:

```
Input:  pdf_name, mode, pages_read, rows_extracted, estimated_tokens
Output: cache/token_log.json (append)

Usage:
  python log_token.py "Annual_Report.pdf" "known" 8 142 900
```

#### archive_pdf.py

Cleans up processed PDFs:

```
Input:  absolute PDF path
Output: PDF moved to input/Archive/ (renamed with _Archive suffix)

Usage:
  python archive_pdf.py /absolute/path/input/Annual_Report.pdf
```

---

## Helper Scripts

### write_excel.py — JSON to Excel Conversion

**Purpose:** Transform extracted JSON data into a formatted Excel workbook

**Algorithm:**
1. Load JSON (sheet_name → list of row dicts)
2. Create openpyxl Workbook
3. For each sheet:
   - Extract headers from first row
   - Format header row (bold, blue background, white text, centered)
   - Append all data rows
   - Freeze panes at row 2
   - Auto-fit column widths (capped at 60 chars)
4. Save workbook to output path

**Key Features:**
- Handles empty sheets gracefully
- Header styling: `#2E75B6` (Accent 1, dark blue)
- Frozen top row for scrolling
- Auto-width respects max 60 characters

**Input/Output:**
```
Input:  write_excel.py <json_file> <xlsx_file>
Output: Excel workbook at <xlsx_file>

Example:
  python write_excel.py /tmp/extracted_2024.json out/Annual_2024.xlsx
```

---

### log_token.py — Token Usage Tracking

**Purpose:** Record token consumption per PDF for cost analysis

**Data Structure:**
```json
[
  {
    "timestamp": "2026-06-30T10:02:00",
    "pdf_name": "Annual_Report_2024.pdf",
    "mode": "new",
    "pages_read": 8,
    "rows_extracted": 142,
    "estimated_tokens": 6400
  },
  {
    "timestamp": "2026-06-30T10:05:30",
    "pdf_name": "Annual_Report_2023.pdf",
    "mode": "known",
    "pages_read": 3,
    "rows_extracted": 142,
    "estimated_tokens": 900
  }
]
```

**Algorithm:**
1. Read existing cache/token_log.json (or create empty list)
2. Build new record: {timestamp, pdf_name, mode, pages, rows, tokens}
3. Append to list
4. Write back to file (pretty JSON)

**Key Features:**
- ISO 8601 timestamps (sortable)
- Cumulative log (never overwrites)
- Mode field distinguishes "new" vs "known" format
- Easily aggregated for reporting

**Input/Output:**
```
Input:  log_token.py <pdf_name> <mode> <pages> <rows> <tokens>
Output: Appended to cache/token_log.json

Example:
  python log_token.py "Annual_2024.pdf" "new" 8 142 6400
```

---

### archive_pdf.py — PDF Archival & Cleanup

**Purpose:** Move processed PDFs out of the main input folder

**Algorithm:**
1. Resolve input PDF path
2. Create input/Archive/ directory (if not exists)
3. Rename PDF: `<stem>_Archive.pdf` (preserves original name for reference)
4. Move to archive directory

**Naming Convention:**
- Original: `input/Annual_Report_2024.pdf`
- Archived: `input/Archive/Annual_Report_2024_Archive.pdf`

**Key Features:**
- Atomic file operation (rename/move)
- Archive suffix makes origin clear
- Automatic directory creation
- Safe: errors halt processing

**Input/Output:**
```
Input:  archive_pdf.py <absolute_pdf_path>
Output: PDF moved to input/Archive/

Example:
  python archive_pdf.py "/absolute/path/input/Annual_Report.pdf"
  # Result: input/Archive/Annual_Report_Archive.pdf
```

---

## Token Optimization Strategy

### How Token Savings Work

The core innovation: **schema caching + fingerprinting**.

#### Token Costs by Format Type

| Format | Scenario | Tokens | Notes |
|--------|----------|--------|-------|
| New Format | First occurrence | 6k–15k | Full PDF read + analysis + template build |
| Known Format | Repeat of same format | 900–3k | 5 pages (TOC) + target pages only |
| Savings | Format 2 after Format 1 | 5–10x cheaper | One-time investment, recurring savings |

#### Real-World Example

```
Scenario: Process 10 annual reports (2016-2025)

WITHOUT caching:
File 1-10: 10 × 6.4k = 64,000 tokens

WITH caching:
File 1:    6.4k tokens (new, save template)
File 2-10: 10 × 0.9k = 9,000 tokens (known, use template)
Total:     15,400 tokens
Savings:   48,600 tokens (76% reduction)
```

#### How the Fingerprinting Works

**Step 1: Create Fingerprint (First 3 Pages)**
```
fingerprint = {
  "title": "Global Fund 2024 Annual Financial Report",
  "key_headings": [
    "Financial Overview",
    "Revenue by Region",
    "Expenditures",
    "Balance Sheet",
    "Cash Flow"
  ],
  "first_table_columns": [
    "Region",
    "Revenue (USD Millions)",
    "Prior Year"
  ]
}
```

**Step 2: Match Against Templates**

Template files in cache/:
- `global_fund_annual_financial_report.json` (existing)
- `vendor_invoices.json` (existing)
- `pdfs_10k_annual_report.json` (existing)

Matching logic: Count overlaps

| Template | Title Match | Headings (5 overlap?) | Columns (2 overlap?) | Score | Match? |
|----------|-------------|----------------------|----------------------|-------|--------|
| global_fund_... | ✓ | ✓ | ✓ | 3/3 | **YES** |
| vendor_invoices | ✗ | ✗ | ✗ | 0/3 | NO |
| pdfs_10k... | ✗ | ✓ | ✗ | 1/3 | NO |

Need ≥2 matches to confirm.

**Step 3: If Known Format — Page Remapping**

Old template says: "Revenue table on page 5"  
New PDF: Page 5 has different content (layout shifted)

Solution:
1. Read pages 1-5 of new PDF (find Table of Contents)
2. Search TOC for "Revenue by Region"
3. Find actual page number: page 7 in this year's report
4. Read only page 7 + other remapped pages
5. Saves ~10 pages of PDF reading

---

## Coding Conventions

### Enforced by Hooks

The project enforces strict conventions via `.claude/` hooks:

#### 1. pdfplumber Context Manager

```python
# ✓ CORRECT
with pdfplumber.open(pdf_path) as pdf:
    page = pdf.pages[0]
    text = page.extract_text()

# ✗ WRONG
pdf = pdfplumber.open(pdf_path)
page = pdf.pages[0]  # Not in with block!
```

#### 2. Exception Handling

```python
# ✓ CORRECT
try:
    value = int(text)
except ValueError:
    value = 0

# ✗ WRONG
try:
    value = int(text)
except:  # Bare except!
    value = 0
```

#### 3. Path Handling

```python
# ✓ CORRECT
from pathlib import Path
output_dir = Path("out")
output_path = output_dir / "file.xlsx"
output_path.parent.mkdir(parents=True, exist_ok=True)

# ✗ WRONG
output_path = f"out/file.xlsx"  # Hardcoded string!
```

#### 4. Logging

```python
# ✓ CORRECT
import logging
log = logging.getLogger(__name__)
log.info(f"Processing {pdf_path}")

# ✗ WRONG
print(f"Processing {pdf_path}")  # print() in src/!
```

#### 5. Dataclasses

```python
# ✓ CORRECT
from dataclasses import dataclass

@dataclass(frozen=True)
class Invoice:
    number: str
    amount: Decimal
    date: date

# ✗ WRONG
@dataclass  # Missing frozen=True
class Invoice:
    ...

class Invoice:  # Not a dataclass at all
    ...
```

#### 6. Type Safety

```python
# ✓ CORRECT
from decimal import Decimal
from datetime import date

total: Decimal = Decimal("1234.56")
invoice_date: date = date(2026, 6, 30)
qty: int = 10

# ✗ WRONG
total: float = 1234.56  # Float for money!
invoice_date: str = "2026-06-30"  # String for date!
```

---

## Adding New PDF Sources

### 3 Paths to Integration

#### Path 1: Full Onboarding (/add-pdf-source) — **Recommended**

```
/add-pdf-source
    │
    ├─ User provides: sourceId, sample PDF, context
    │
    ├─ [1] pdf-analyst: Analyzes PDF layout
    ├─ [2] extractor-builder: Generates extraction code
    ├─ [3] excel-writer-builder: Generates formatting code
    ├─ [4] test-builder: Generates test suite
    ├─ [5] extractor-auditor: Audits generated code (20 checks)
    │
    ├─ [6] pytest: Run tests
    ├─ [7] CLI e2e: Test extraction end-to-end
    ├─ [8] Manual verification: Spot-check Excel output
    │
    └─ Source is registered & tested ✓

Time: ~30 min  
Effort: User watches & approves  
Result: Production-ready source
```

#### Path 2: Manual Generation (/gen-extractor + /gen-tests)

```
Step 1: /analyze-pdf <sample.pdf>
        └─ Get Markdown analysis

Step 2: /gen-extractor
        └─ Generate code based on analysis

Step 3: /gen-tests
        └─ Generate test suite

Step 4: pytest
        └─ Run tests

Time: ~15 min (if you write code manually)  
Effort: Moderate  
Result: Code quality depends on manual implementation
```

#### Path 3: Legacy CLI (python -m pdf_to_excel)

For already-onboarded sources:

```
python -m pdf_to_excel                  # Batch all PDFs
python -m pdf_to_excel <source> <pdf> <xlsx>  # Single file
```

This uses existing `src/pdf_to_excel/<source>/` code directly.

### Step-by-Step: Adding a New Source

#### 1. Prepare Sample PDF

```bash
# Place sample PDF in input/
input/
  └─ vendor_invoices_sample.pdf
```

#### 2. Run /add-pdf-source

```
/add-pdf-source

? Source ID (snake_case): vendor_invoices
? Sample PDF path: /absolute/path/input/vendor_invoices_sample.pdf
? Domain context: Monthly vendor invoices from ACME Corp
? Desired Excel layout (optional): [Sheet: Invoices, LineItems]
```

#### 3. Review pdf-analyst Output

The agent produces Markdown with 7 sections:
- File overview
- Region map (with bounding boxes)
- Field inventory
- Table inventory
- Proposed Excel layout
- Extraction strategy (per region)
- Edge cases & warnings

**User approves or requests changes:**
```
✓ Analysis looks good, proceed
✗ Analysis has issues, ask me to revise
```

#### 4. Code Generation

Once approved, the next 3 agents run automatically:

**extractor-builder** generates:
- `src/pdf_to_excel/vendor_invoices/models.py`
- `src/pdf_to_excel/vendor_invoices/regions.py`
- `src/pdf_to_excel/vendor_invoices/extractor.py`
- `src/pdf_to_excel/vendor_invoices/__init__.py`
- Patches `src/pdf_to_excel/registry.py`

**excel-writer-builder** generates:
- `src/pdf_to_excel/vendor_invoices/excel_writer.py`

**test-builder** generates:
- `tests/test_vendor_invoices_extractor.py`

#### 5. Quality Assurance

**extractor-auditor** checks:
- 20-point checklist
- Reports PASS ✓ or FAIL ✗
- Stop if any failures (fix then re-run)

#### 6. Testing

```bash
# Run tests
pytest tests/test_vendor_invoices_extractor.py -v

# Run CLI e2e
python -m pdf_to_excel vendor_invoices \
  tests/fixtures/vendor_invoices.pdf out.xlsx
```

#### 7. Manual Verification

```
✓ Open out.xlsx in Excel
✓ Spot-check 3 random rows vs PDF
✓ Verify formatting (headers, widths, freezing)
✓ Verify data types (dates, currency, numbers)
```

#### 8. Deploy

Source is now ready:

```bash
# Process new invoice PDFs
/extract-pdf input/vendor_invoices_2026_Q3.pdf
```

---

## Performance & Scaling

### Token Budget Planning

| Scenario | Cost | Notes |
|----------|------|-------|
| Extract 1 new format | 6-15k | Full PDF analysis |
| Extract 1 known format | 900-3k | Reuse template |
| Onboard new source (/add-pdf-source) | 30-50k | 5 agents + code gen |
| Audit extracted code | 5-8k | Quality assurance |
| Monthly processing (10 reports, 1 format) | ~15k | 1 new + 9 known |
| Monthly processing (10 reports, 5 formats) | ~45k | 5 new + 5 known |

### Optimization Tips

1. **Reuse formats** — If you have 10 annual reports of the same type, cache saves 85% tokens
2. **Batch process** — Run `/extract-pdf` once for all new files (not individual runs)
3. **Monitor token_log.json** — Track costs per source
4. **Template maintenance** — Occasionally review cache templates for accuracy

---

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| pdf-extractor returns empty JSON | PDF is scanned/image-only | Use OCR (Tesseract, Azure Form Recognizer) |
| write_excel.py crashes | JSON has invalid data types | Check agent output for NaN, None, mistyped fields |
| Archive fails | PDF still open in another process | Close PDF, retry |
| Template mismatch | Fingerprint doesn't match despite similar format | Manually delete cache template, re-run (new format) |
| Tests fail | Golden file differs from extracted output | Review golden file expectations, update if format changed |

---

## Summary Table

### Workflows at a Glance

| Workflow | Command | Agents/Scripts | Time | Tokens | When to Use |
|----------|---------|---|------|--------|------------|
| **Extract PDFs** | `/extract-pdf` | pdf-extractor + 3 helpers | ~2 min | 900-15k | Main workflow (batch) |
| **Onboard Source** | `/add-pdf-source` | 5 agents + auditor | ~30 min | 30-50k | New PDF format |
| **Analyze Only** | `/analyze-pdf` | pdf-analyst | ~5 min | 10-20k | Understand layout first |
| **Generate Code** | `/gen-extractor` | extractor-builder + excel-writer-builder | ~10 min | 12-20k | Manual source setup |
| **Generate Tests** | `/gen-tests` | test-builder | ~5 min | 8-12k | After extraction code |
| **Audit Code** | `/audit-extractor` | extractor-auditor | ~3 min | 5-8k | Before deploying source |
| **View Costs** | `/show-token-log` | (local file read) | <1 sec | 0 | Track spending |

### Tools Used

| Tool | Type | Purpose | Model |
|------|------|---------|-------|
| **Read** | Built-in | PDF text extraction, code review | N/A |
| **Write** | Built-in | Generate Python files | N/A |
| **Edit** | Built-in | Patch existing files (registry.py) | N/A |
| **Glob** | Built-in | Find template files in cache/ | N/A |
| **Grep** | Built-in | Search for patterns in code | N/A |
| **Bash** | Built-in | Run pytest, CLI tests | N/A |
| **pdf-extractor** | Agent | Extract PDF data | Sonnet |
| **pdf-analyst** | Agent | Analyze PDF layout | Sonnet |
| **extractor-builder** | Agent | Generate extraction code | Sonnet |
| **excel-writer-builder** | Agent | Generate formatting code | Sonnet |
| **test-builder** | Agent | Generate test suite | Sonnet |
| **extractor-auditor** | Agent | Quality assurance checks | Sonnet |

---

## Final Notes

### Design Philosophy

This project embodies a **"AI-first, cache-first"** philosophy:

1. **AI-First** — Claude agents handle PDF analysis, not hardcoded rules
2. **Cache-First** — Schema caching is central to cost optimization
3. **Modular** — Each step (extract, format, log, archive) is independent
4. **Type-Safe** — Strict types prevent data corruption
5. **Auditable** — Generated code is reviewed by auditor before deployment

### Key Success Factors

- **Fingerprinting** catches format similarities → enables caching
- **Template schema** is reusable across years/editions
- **Helper scripts** are lightweight (no AI needed)
- **Coding conventions** prevent common bugs
- **20-point auditor** ensures code quality

### Future Enhancements

Potential improvements (not implemented):

1. **OCR for scanned PDFs** — Add Tesseract/Azure OCR support
2. **Multi-format validation** — Cross-check extracted data against known schemas
3. **Incremental caching** — Cache per-page (not just per-template)
4. **Custom formatting** — User-provided Jinja2 templates for Excel styling
5. **Streaming extraction** — Process large PDFs in chunks
6. **Change detection** — Alert if PDF layout shifts unexpectedly

---

## Document Metadata

**Created:** 2026-06-30  
**Author:** Claude Code Documentation  
**Project:** PDF-to-Excel Document Extraction  
**Version:** 2.0 (Agent-based)  
**Scope:** Complete architecture, workflows, tools, and conventions  
**Audience:** Developers, DevOps, Product Managers  

---

**END OF DOCUMENTATION**
