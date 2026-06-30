"""Move a processed PDF from input/ to input/Archive/.

Usage:
    python archive_pdf.py <pdf_path>
"""
from __future__ import annotations

import sys
from pathlib import Path

def archive(pdf_path: Path) -> None:
    archive_dir = pdf_path.parent / "Archive"
    archive_dir.mkdir(exist_ok=True)
    dest = archive_dir / f"{pdf_path.stem}_Archive{pdf_path.suffix}"
    pdf_path.rename(dest)
    print(f"Archived: {pdf_path.name} -> {dest}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python archive_pdf.py <pdf_path>")
        sys.exit(1)
    p = Path(sys.argv[1])
    if not p.is_file():
        print(f"File not found: {p}")
        sys.exit(1)
    archive(p)
