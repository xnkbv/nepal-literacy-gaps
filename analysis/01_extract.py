"""Stage 1 - Extract.

For every Excel/CSV file in data/raw/:
  1. write an inspection report to data/processed/inspection/<file>.txt
  2. save each sheet as a flat CSV in data/processed/extracted/

Raw files are only read, never changed. No cleaning happens here.
"""
import pandas as pd

from common import (RAW, EXTRACTED, INSPECTION, extract_table, find_table_layout,
                    has_devanagari, merged_ranges, read_raw_sheets)

RAW_TYPES = {".xlsx", ".xls", ".csv"}

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_colwidth", 25)


def inspect_sheet(sheet_name, df, merges):
    """Return (report lines, extracted table) for one sheet."""
    lines = [
        f"--- Sheet: {sheet_name} ---",
        f"Size as read: {df.shape[0]} rows x {df.shape[1]} columns",
        f"Merged cell blocks: {len(merges)} {merges[:10]}",
        "",
        "First 8 rows exactly as read:",
        df.head(8).to_string(),
        "",
    ]

    header_start, header_end = find_table_layout(df)
    table = extract_table(df)

    lines += [
        f"Title rows: {header_start} row(s) above the header",
        f"Header rows: {header_start} to {header_end - 1}",
        f"Table: {table.shape[0]} rows x {table.shape[1]} columns",
        "",
        "Column names after flattening:",
    ]
    lines += [f"  [{i}] {name}" for i, name in enumerate(table.columns)]

    # Text columns: how many distinct labels, and are any in Nepali?
    lines += ["", "Text columns (distinct values, first 8):"]
    for col in table.columns:
        values = table[col].dropna().astype(str)
        numeric_share = pd.to_numeric(values, errors="coerce").notna().mean()
        if len(values) and numeric_share < 0.5:
            distinct = values.unique()
            nepali = sum(has_devanagari(v) for v in distinct)
            lines.append(f"  {col}: {len(distinct)} distinct, {nepali} in Nepali "
                         f"-> {list(distinct[:8])}")

    lines += ["", "First 5 rows of the table:", table.head(5).to_string(), ""]
    return lines, table


def main():
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    INSPECTION.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in RAW.iterdir() if p.suffix.lower() in RAW_TYPES)
    assert files, f"No Excel/CSV files found in {RAW}"

    for path in files:
        print(f"Reading {path.name} ...")
        sheets = read_raw_sheets(path)
        merges = merged_ranges(path)
        report = [f"FILE: {path.name}", f"Sheets: {list(sheets)}", ""]

        for sheet_name, df in sheets.items():
            lines, table = inspect_sheet(sheet_name, df, merges.get(sheet_name, []))
            report += lines

            out_csv = EXTRACTED / f"{path.stem}.csv" if len(sheets) == 1 \
                else EXTRACTED / f"{path.stem}__{sheet_name}.csv"
            table.to_csv(out_csv, index=False, encoding="utf-8-sig")
            report.append(f"Saved: data/processed/extracted/{out_csv.name}")
            report.append("")

        text = "\n".join(report)
        (INSPECTION / f"{path.stem}.txt").write_text(text, encoding="utf-8")
        print(text)
        print("=" * 100)

    print(f"Done. Reports in {INSPECTION}, tables in {EXTRACTED}")


if __name__ == "__main__":
    main()