"""Append a token usage record to cache/token_log.json.

Usage:
    python log_token.py <pdf_name> <mode> <pages_read> <rows_extracted> <estimated_tokens>

Arguments:
    pdf_name          Original PDF filename (e.g. "Annual Report 2024.pdf")
    mode              "new" or "known"
    pages_read        Integer — number of pages read by the agent
    rows_extracted    Integer — total data rows extracted across all sheets
    estimated_tokens  Integer — estimated tokens consumed

Each record saved to cache/token_log.json:
{
    "timestamp":        "2026-06-29T10:02:00",
    "pdf_name":         "Annual Report 2024.pdf",
    "mode":             "new",
    "pages_read":       8,
    "rows_extracted":   142,
    "estimated_tokens": 6400
}
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

TOKEN_LOG = Path(__file__).parent / "cache" / "token_log.json"


def append_log(
    pdf_name: str,
    mode: str,
    pages_read: int,
    rows_extracted: int,
    estimated_tokens: int,
) -> None:
    TOKEN_LOG.parent.mkdir(exist_ok=True)

    existing: list = []
    if TOKEN_LOG.exists():
        try:
            existing = json.loads(TOKEN_LOG.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            existing = []

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "pdf_name": pdf_name,
        "mode": mode,
        "pages_read": pages_read,
        "rows_extracted": rows_extracted,
        "estimated_tokens": estimated_tokens,
    }

    existing.append(record)
    TOKEN_LOG.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Token log updated: {record}")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print("Usage: python log_token.py <pdf_name> <mode> <pages_read> <rows_extracted> <estimated_tokens>")
        sys.exit(1)

    append_log(
        pdf_name=sys.argv[1],
        mode=sys.argv[2],
        pages_read=int(sys.argv[3]),
        rows_extracted=int(sys.argv[4]),
        estimated_tokens=int(sys.argv[5]),
    )
