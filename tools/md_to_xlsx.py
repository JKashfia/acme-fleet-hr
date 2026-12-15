"""Make an Excel copy of AI-DLC / BMAD markdown business documents.

Usage: python tools/md_to_xlsx.py [--out-dir DIR] FILE.md [FILE.md ...]

Each FILE.md produces FILE.xlsx in DIR (default: beside the .md); the .md stays the source.
- Sheet "Document": every non-table line in order (type, heading level, text).
- One sheet per markdown table, named after the nearest heading above it.
Re-run after editing a .md to refresh its .xlsx.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="DDEBF7")
BOLD = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")
INVALID_SHEET_CHARS = re.compile(r"[\[\]\*\?/\\:]")
SEPARATOR = re.compile(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?")


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def sheet_title(heading: str, used: set[str]) -> str:
    base = (INVALID_SHEET_CHARS.sub("", heading).strip() or "Table")[:28]
    title, n = base, 2
    while title.lower() in used:
        title = f"{base[:25]} ({n})"
        n += 1
    used.add(title.lower())
    return title


def header_row(ws, values: list) -> None:
    ws.append(values)
    for cell in ws[1]:
        cell.font, cell.fill = BOLD, HEADER_FILL


def finish_sheet(ws, widths: dict[int, int]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = min(max(width + 2, 10), 80)
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = WRAP
    ws.freeze_panes = "A2"


def convert(md_path: Path, out_dir: Path | None = None) -> Path:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    wb = Workbook()
    doc = wb.active
    doc.title = "Document"
    header_row(doc, ["Type", "Level", "Text"])
    used = {"document"}
    heading = md_path.stem
    in_code = False
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if in_code:
            doc.append(["code", "", line])
            i += 1
            continue
        next_line = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if stripped.startswith("|") and SEPARATOR.fullmatch(next_line):
            header = split_row(line)
            ws = wb.create_sheet(sheet_title(heading, used))
            header_row(ws, header)
            widths = {c + 1: len(h) for c, h in enumerate(header)}
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = split_row(lines[i])
                ws.append(row)
                for c, value in enumerate(row):
                    widths[c + 1] = max(widths.get(c + 1, 0), len(value))
                i += 1
            finish_sheet(ws, widths)
            doc.append(["table", "", f"(see sheet '{ws.title}')"])
            continue
        if stripped:
            match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if match:
                heading = match.group(2)
                doc.append(["heading", len(match.group(1)), heading])
                doc.cell(row=doc.max_row, column=3).font = BOLD
            elif re.match(r"^([-*]|\d+\.)\s+", stripped):
                doc.append(["list", "", stripped])
            else:
                doc.append(["text", "", stripped])
        i += 1
    finish_sheet(doc, {1: 10, 2: 6, 3: 60})
    out = (out_dir or md_path.parent) / f"{md_path.stem}.xlsx"
    wb.save(out)
    return out


def main(argv: list[str]) -> int:
    out_dir = None
    if argv[:1] == ["--out-dir"] and len(argv) > 1:
        out_dir, argv = Path(argv[1]), argv[2:]
    if not argv:
        print(__doc__)
        return 2
    for arg in argv:
        print(f"wrote {convert(Path(arg), out_dir)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
