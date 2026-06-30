Display a summary of token usage from cache/token_log.json.

Shows how many tokens were consumed per PDF file, whether it was a new or known format, and totals.

## What this command does

1. Read `cache/token_log.json`
2. If empty or missing, report: "No token usage recorded yet. Run /extract-pdf first."
3. Otherwise print a formatted table:

```
── Token Usage Log ──────────────────────────────────────────────────────
#   Timestamp            File                        Mode    Pages  Rows   Tokens
1   2026-06-29 10:02     annual_report_2024.pdf      new     8      142    ~6,400
2   2026-06-29 10:05     annual_report_2023.pdf      known   3      142    ~900
3   2026-06-29 14:22     proxy_statement.pdf         new     12     310    ~9,600
4   2026-06-29 14:25     proxy_statement_2023.pdf    known   12     298    ~3,600
─────────────────────────────────────────────────────────────────────────
Total runs: 4  |  New formats: 2  |  Known formats: 2
Total estimated tokens: ~20,500
Average per new format:  ~8,000
Average per known format: ~2,250
Token savings from cache: ~11,200 tokens saved vs always running fresh
```

4. Optionally accept a `--last N` argument to show only the last N entries.

## Token savings calculation

For each "known" run, the savings = (average new-format token cost) − (actual known-format token cost).
Sum these across all known runs to get total savings.

$ARGUMENTS
