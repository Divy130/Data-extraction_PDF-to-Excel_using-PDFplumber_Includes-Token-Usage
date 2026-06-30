"""Write extracted JSON data to an Excel workbook.

Usage:
    python write_excel.py <json_data_file> <output_xlsx_path>

The json_data_file must contain a JSON object:
    { "Sheet Name": [{"col1": val, "col2": val}, ...], ... }

The output xlsx filename matches the source PDF name (same stem, .xlsx extension).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def write_excel(data: dict, output_path: Path) -> None:
    wb = Workbook()
    wb.remove(wb.active)

    for sheet_name, rows in data.items():
        ws = wb.create_sheet(title=str(sheet_name)[:31])
        if not rows:
            continue

        headers = list(rows[0].keys())

        # Header row — bold, light blue fill
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2E75B6")
            cell.alignment = Alignment(horizontal="center")

        ws.freeze_panes = "A2"

        # Data rows
        for row in rows:
            ws.append([row.get(h) for h in headers])

        # Auto column widths
        for i, col in enumerate(ws.columns, 1):
            max_len = max((len(str(c.value or "")) for c in col), default=8)
            ws.column_dimensions[get_column_letter(i)].width = min(max_len + 3, 60)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"Written: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python write_excel.py <json_data_file> <output_xlsx_path>")
        sys.exit(1)

    json_path = Path(sys.argv[1])
    xlsx_path = Path(sys.argv[2])

    with json_path.open(encoding="utf-8") as f:
        data = json.load(f)

    write_excel(data, xlsx_path)
