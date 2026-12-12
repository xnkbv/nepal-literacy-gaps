"""Shared settings and helpers used by every stage of the pipeline."""
from pathlib import Path
import re
import sys

import pandas as pd
from openpyxl import load_workbook

# Let the Windows terminal print Nepali text
sys.stdout.reconfigure(encoding="utf-8")

# ---------- Folders ----------
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXTRACTED = PROCESSED / "extracted"
INSPECTION = PROCESSED / "inspection"
OUTPUTS = ROOT / "outputs"

# ---------- Project settings ----------
SOURCE_NOTE = "Source: National Population and Housing Census 2021, NSO"
RATE_TOLERANCE = 0.5           # flag published vs recalculated rates further apart than this
SMALL_GROUP_THRESHOLD = 10_000  # groups smaller than this are flagged small_group

# ---------- Number cleaning ----------
NEPALI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def to_number(value):
    """Turn '1,23,456', '४५.६', ' 12 ' or '-' into a float (or None)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).translate(NEPALI_DIGITS)
    text = re.sub(r"[,\s%]", "", text)
    if text in {"", "-", "–", "—", "..", "NA", "na"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def has_devanagari(text) -> bool:
    """True if the text contains Nepali (Devanagari) letters."""
    return bool(re.search(r"[\u0900-\u097F]", str(text)))


# ---------- Reading raw files ----------
def read_raw_sheets(path: Path) -> dict:
    """Read every sheet of an Excel file (or a CSV) exactly as it is.

    Returns {sheet_name: table}. No header guessing yet.
    """
    suffix = path.suffix.lower()

    if suffix == ".csv":
        for encoding in ["utf-8-sig", "utf-8", "cp1252", "latin1"]:
            try:
                return {"csv": pd.read_csv(path, header=None, dtype=object,
                                           encoding=encoding)}
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not read the text in {path.name}")

    if suffix == ".xlsx":
        return read_xlsx_filling_merged(path)

    if suffix == ".xls":
        return pd.read_excel(path, header=None, sheet_name=None, dtype=object)

    raise ValueError(f"Not an Excel or CSV file: {path.name}")


def read_xlsx_filling_merged(path: Path) -> dict:
    """Read an .xlsx file, copying each merged cell's text into every cell it covers."""
    workbook = load_workbook(path, data_only=True)
    sheets = {}
    for ws in workbook.worksheets:
        for merged in list(ws.merged_cells.ranges):
            value = ws.cell(merged.min_row, merged.min_col).value
            ws.unmerge_cells(str(merged))
            for row in ws.iter_rows(min_row=merged.min_row, max_row=merged.max_row,
                                    min_col=merged.min_col, max_col=merged.max_col):
                for cell in row:
                    cell.value = value
        sheets[ws.title] = pd.DataFrame(list(ws.values), dtype=object)
    return sheets


def merged_ranges(path: Path) -> dict:
    """List the merged cell blocks per sheet, e.g. {'Sheet1': ['B3:D3']} (.xlsx only)."""
    if path.suffix.lower() != ".xlsx":
        return {}
    workbook = load_workbook(path)
    return {ws.title: [str(r) for r in ws.merged_cells.ranges]
            for ws in workbook.worksheets}