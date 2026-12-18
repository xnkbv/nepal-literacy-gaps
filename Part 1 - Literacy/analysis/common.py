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


# ---------- Finding and flattening headers ----------
def filled_cells(row: pd.Series) -> pd.Series:
    """The non-empty cells of one row."""
    row = row.dropna()
    return row[row.astype(str).str.strip() != ""]


def find_table_layout(df: pd.DataFrame) -> tuple:
    """Guess (header_start, header_end) row positions; the header is rows
    header_start .. header_end - 1 and everything after it is the table body.

    The first row where most filled cells are numbers is the first data row.
    The header is the nearest block above it whose rows have 2+ different
    values. A row with only one value (a merged title, or a label like
    "Nepal") is not a header row.
    """
    data_start = None
    for i in range(len(df)):
        cells = filled_cells(df.iloc[i])
        numbers = sum(to_number(v) is not None for v in cells)
        if numbers >= 2 and numbers >= 0.5 * len(cells):
            data_start = i
            break
    if data_start is None:
        raise ValueError("No rows of numbers found")

    # Walk upwards: skip blank rows and single labels (like "Nepal") until
    # the header block, then stop at the first row above it that isn't header.
    header_rows = []
    for i in range(data_start - 1, -1, -1):
        cells = filled_cells(df.iloc[i])
        if cells.astype(str).nunique() >= 2:
            header_rows.append(i)
        elif header_rows:
            break
    if not header_rows:
        return data_start, data_start
    return min(header_rows), max(header_rows) + 1


def flatten_headers(df: pd.DataFrame, header_start: int, header_end: int) -> list:
    """Join a multi-row header into one name per column, e.g. 'Male | Read Only'."""
    block = df.iloc[header_start:header_end]
    names = []
    for col in block.columns:
        parts = []
        for value in block[col]:
            text = "" if value is None or pd.isna(value) else " ".join(str(value).split())
            if text and text not in parts:
                parts.append(text)
        names.append(" | ".join(parts) if parts else f"col_{col}")

    # Give repeated names a number so every column name is unique
    counts = {}
    unique = []
    for name in names:
        counts[name] = counts.get(name, 0) + 1
        unique.append(name if counts[name] == 1 else f"{name}_{counts[name]}")
    return unique


def extract_table(df: pd.DataFrame) -> pd.DataFrame:
    """Raw sheet -> table with one header row; title rows and empty rows/columns removed."""
    header_start, header_end = find_table_layout(df)
    table = df.iloc[header_end:].copy()
    table.columns = flatten_headers(df, header_start, header_end)
    table = table.replace(r"^\s*$", None, regex=True)
    table = table.dropna(how="all").dropna(axis=1, how="all")
    return table.reset_index(drop=True)