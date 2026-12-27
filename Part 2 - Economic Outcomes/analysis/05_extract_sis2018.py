"""Part 2, survey step 2: extract the approved Annex C tables of the Nepal Social Inclusion Survey 2018 (State of Social Inclusion in Nepal).

Source: Gurung, Pradhan & Shakya (Central Department of Anthropology, Tribhuvan University, 2020).
Printed page = PDF page - 34.

The annex pages print 2 to 4 side-by-side blocks of rows, so plain text extraction mixes lines.
This script reads word positions, splits each page into blocks by the x position of each
"Caste/ethnicity" header, and rebuilds one row per group. A name that wraps onto a second line
has its second part (e.g. "(MD)") joined to the row above.

Nothing is filled in. A row with a missing number is stopped on, not repaired.
Outputs (data/processed/sis2018/): one wide CSV per table, sis2018_values_long.csv,
sis2018_aggregate_rows.csv (starred "All ..." rows and "Subtotal" rows, kept apart from the 88 groups),
sis2018_extraction_checks.txt.
"""
import re
import sys
import pandas as pd
import pdfplumber
from common import RAW, PROCESSED

PDF = RAW / "sis2018" / "State_of_Social_Inclusion_in_Nepal_2018.pdf"
OUT = PROCESSED / "sis2018"
OUT.mkdir(parents=True, exist_ok=True)
OFFSET = 34  # printed page = PDF page - 34

NUM = re.compile(r"^-?[\d,]+(\.\d+)?$")
CODE = re.compile(r"\((HB|HC|MBC|MOC|HD|MD|M/HJ|TJ)\)\s*$")

# table id -> (pdf page, title regex, value columns, unit, base, year label per column)
TABLES = {
    "4.2": (232, ["male", "female", "both_sexes", "gpi"], "% literate", "population aged 6+", "2018"),
    "4.4": (234, ["male", "female", "both_sexes", "gpi"], "% completed grade 8 or above", "population aged 18+", "2018"),
    "5.6": (247, ["pct"], "% of households with land", "households", "2018"),
    "5.7": (247, ["pct"], "% of households with a woman who owns land", "households", "2018"),
    "5.8": (248, ["pct"], "% of households sharecropping", "households", "2018"),
    "5.10": (249, ["agriculture", "non_agriculture", "casual_labour"], "% of households by main occupation", "households", "2018"),
    "5.11": (250, ["agriculture", "non_agriculture", "casual_labour"], "% of households by major source of cash income", "households", "2018"),
    "5.12": (251, ["pct"], "% of households with at least one member out-migrated for work", "households", "2018"),
    "5.17A": (255, ["nsis_2012", "nsis_2018", "pct_change"], "NPR per person per year (2012, 2018) and % change", "persons (per capita)", "2012 and 2018"),
    "5.18": (257, ["pct"], "% of households spending more than 2/3 of consumption on food", "households", "2018"),
    "5.19": (257, ["pct"], "% of households with food sufficiency all year round from own production", "households", "2018"),
    "5.20": (258, ["ppi_2012", "ppi_2018", "pct_change"], "Poverty Probability Index, % of households (modelled)", "households", "2012 and 2018"),
}


def table_rows(page, tid):
    """Rows of table `tid` on a page: list of dicts with block, seq, raw name, numbers."""
    lines = page.extract_text_lines(return_chars=False)
    title_tops = []
    for ln in lines:
        m = re.match(r"ANNEX\s+(\d+\.\d+[AB]?)\b", ln["text"])
        if m:
            title_tops.append((ln["top"], m.group(1)))
    mine = [t for t, i in title_tops if i == tid]
    assert len(mine) == 1, f"title for {tid} found {len(mine)} times"
    top = mine[0]
    later = [t for t, i in title_tops if t > top]
    bottom = min(later) if later else page.height
    footer = [ln["top"] for ln in lines if ln["text"].startswith("STATE OF SOCIAL INCLUSION") or re.match(r"^\d+ STATE OF SOCIAL", ln["text"])]
    if footer:
        bottom = min(bottom, min(f for f in footer if f > top) if any(f > top for f in footer) else bottom)

    words = [w for w in page.extract_words(x_tolerance=1.5, y_tolerance=2) if top <= w["top"] < bottom]
    # block starts = x of each "Caste/ethnicity" header word in this table
    hdr = sorted(w["x0"] for w in words if re.match(r"Caste/[Ee]thnicity", w["text"]) and w["top"] < top + 60)
    assert hdr, f"no header in {tid}"
    edges = [h - 2 for h in hdr] + [page.width]
    out = []
    for b in range(len(hdr)):
        bw = [w for w in words if edges[b] <= w["x0"] < edges[b + 1]]
        # group into lines by `top`
        bw.sort(key=lambda w: (round(w["top"]), w["x0"]))
        grouped, cur, cur_top = [], [], None
        for w in bw:
            if cur_top is None or abs(w["top"] - cur_top) <= 2.5:
                cur.append(w)
                cur_top = w["top"] if cur_top is None else cur_top
            else:
                grouped.append(cur)
                cur, cur_top = [w], w["top"]
        if cur:
            grouped.append(cur)
        started = False
        for g in grouped:
            toks = [w["text"] for w in sorted(g, key=lambda w: w["x0"])]
            nums = []
            while toks and NUM.match(toks[-1]):
                nums.insert(0, toks.pop())
            name = " ".join(toks)
            if nums:
                started = True
                out.append({"block": b + 1, "name_raw": name, "nums": nums})
            elif started and out:
                out[-1]["name_raw"] += " " + name  # wrapped name
    return out


def to_float(s):
    return float(s.replace(",", ""))


def clean_name(raw):
    name = raw.strip()
    star = name.endswith("*")
    name = name.rstrip("*").strip()
    m = CODE.search(name)
    code = m.group(1) if m else ""
    if m:
        name = name[: m.start()].strip()
    return name, code, star


def main():
    pdf = pdfplumber.open(PDF)
    long_rows, aggregate_rows, checks = [], [], []
    frames = {}
    for tid, (pno, cols, unit, base, year) in TABLES.items():
        rows = table_rows(pdf.pages[pno - 1], tid)
        recs, aggs = [], []
        block_no = 1  # 5.18 / 5.20 print "Subtotal" rows closing a sorted block of groups
        for r in rows:
            name, code, star = clean_name(r["name_raw"])
            nums = r["nums"]
            if len(nums) != len(cols):
                sys.exit(f"{tid}: row '{r['name_raw']}' has {len(nums)} numbers, expected {len(cols)}: {nums}")
            vals = [to_float(n) for n in nums]
            if name.lower() == "subtotal":
                aggs.append({"annex_table": tid, "pdf_page": pno, "printed_page": pno - OFFSET, "row_type": "subtotal",
                             "label": f"Subtotal after sorted block {block_no}", "block_after": block_no,
                             **dict(zip(cols, vals))})
                block_no += 1
                continue
            if name.startswith("All "):
                aggs.append({"annex_table": tid, "pdf_page": pno, "printed_page": pno - OFFSET, "row_type": "all_group_aggregate",
                             "label": name + (" *" if star else ""), "block_after": "", **dict(zip(cols, vals))})
                continue
            recs.append({"annex_table": tid, "pdf_page": pno, "printed_page": pno - OFFSET, "year": year,
                         "group_name": name, "survey_code": code, "group_key": f"{name} ({code})" if code else name,
                         "ppi_sorted_block": block_no if tid == "5.20" else "",
                         **dict(zip(cols, vals))})
        df = pd.DataFrame(recs)
        if tid != "5.20":
            df = df.drop(columns=["ppi_sorted_block"])
        frames[tid] = df
        n = len(df)
        dup = df["group_key"][df["group_key"].duplicated()].tolist()
        checks.append(f"Annex {tid} (PDF p.{pno}, printed p.{pno - OFFSET}): {n} group rows, {len(aggs)} aggregate rows, duplicates: {dup or 'none'}")
        aggregate_rows += aggs
        df.to_csv(OUT / f"sis2018_annex_{tid.replace('.', '_')}.csv", index=False, encoding="utf-8-sig")
        for _, rec in df.iterrows():
            for c in cols:
                long_rows.append({"annex_table": tid, "pdf_page": pno, "printed_page": pno - OFFSET, "year": year,
                                  "group_key": rec["group_key"], "measure": c, "unit": unit, "base": base, "value": rec[c]})
    pd.DataFrame(long_rows).to_csv(OUT / "sis2018_values_long.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(aggregate_rows).to_csv(OUT / "sis2018_aggregate_rows.csv", index=False, encoding="utf-8-sig")
    (OUT / "sis2018_extraction_checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print("\n".join(checks))


if __name__ == "__main__":
    main()
