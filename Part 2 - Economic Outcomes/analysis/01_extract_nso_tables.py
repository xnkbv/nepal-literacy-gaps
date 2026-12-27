"""Step 1 - extract three tables from NSO "Education and Inclusion in Nepal" (2025).

Writes tidy CSVs to data/processed/ (one row per number, with report page and
table number so every figure can be traced back to the PDF):
  nso_t5_2_literacy_by_age.csv       Table 5.2  (PDF pages 92-93, printed pages 61-62)
  nso_a3_2_school_attendance.csv     Table A3.2 (PDF page 163, printed page 132)
  nso_a4_2_attainment.csv            Table A4.2 (PDF page 191, printed page 160)
  nso_extraction_checks.txt          title, age bands, base population and checks

Numbers are copied as printed. Nothing is estimated; cells the report does not
print are listed in the checks file.
"""
import re

import pandas as pd
import pdfplumber

from common import NSO_PDF, PROCESSED, NSO_CATEGORIES

NUM = re.compile(r"^-?\d+(\.\d+)?$")
PRINTED_OFFSET = {92: 61, 93: 62, 163: 132, 191: 160}   # PDF page -> printed page

# report order of the caste rows
ORDER_9 = list(NSO_CATEGORIES) + ["Total"]
ORDER_6 = ORDER_9[:6]   # Table A3.2 prints only six caste rows


def numeric_rows(text: str, width: int) -> list:
    """Lines whose last `width` tokens are all numbers -> list of the numbers."""
    rows = []
    for line in text.splitlines():
        tokens = line.split()
        if len(tokens) >= width and all(NUM.match(t) for t in tokens[-width:]):
            rows.append([float(t) for t in tokens[-width:]])
    return rows


def page_text(pdf, n):
    return pdf.pages[n - 1].extract_text() or ""


def table_5_2(pdf, checks):
    text = page_text(pdf, 92).split("Table 5.2:")[1] + "\n" + page_text(pdf, 93).split("Source: NPHC")[0]
    rows = numeric_rows(text, 12)
    assert len(rows) == 9, f"Table 5.2: expected 9 rows, found {len(rows)}"
    bands = [("Adult", "18+ years"), ("Adolescent", "10-19 years"),
             ("Child", "<18 years"), ("Overall", "5+ years")]
    out = []
    for cat, vals in zip(ORDER_9, rows):
        for b, (band, age_def) in enumerate(bands):
            for s, sex in enumerate(["Male", "Female", "Both"]):
                out.append({"table": "5.2", "pdf_page": 92 if cat in ORDER_9[:4] else 93,
                            "printed_page": 61 if cat in ORDER_9[:4] else 62,
                            "category": cat, "age_band": band, "age_definition": age_def,
                            "sex": sex, "literacy_rate": vals[b * 3 + s],
                            "base_population": f"population aged {age_def.replace('+ years', '+').replace(' years', '')}"})
    df = pd.DataFrame(out)

    # check: does the printed Child column just repeat the Adolescent column?
    piv = df.pivot_table(index=["category", "sex"], columns="age_band", values="literacy_rate")
    same = (piv["Child"] == piv["Adolescent"]).all()
    checks.append(f"Table 5.2: 'Child (<18)' equals 'Adolescent (10-19)' in {int((piv['Child'] == piv['Adolescent']).sum())} of {len(piv)} "
                  f"category-sex cells (all identical: {same}). Two different age groups cannot give identical rates "
                  f"for every row, so the Child column looks like a copy of the Adolescent column in the report. "
                  f"Child values are kept as printed but flagged and NOT used in the analysis.")
    df["qa_flag"] = ""
    df.loc[df.age_band == "Child", "qa_flag"] = "Identical to Adolescent column in every row; likely duplicated in the report"
    df.loc[df.age_band == "Adolescent", "qa_flag"] = "Report text (p.62) quotes higher adolescent rates (>99% Hill castes; ~83/78% Madhesh Dalits) than this table prints; table used as printed"
    return df


def table_a3_2(pdf, checks):
    text = page_text(pdf, 163).split("Table A3.2:")[1].split("Wealth quintile")[0]
    rows = numeric_rows(text, 6)
    assert len(rows) == 6, f"Table A3.2: expected 6 caste rows, found {len(rows)}"
    cols = ["Currently attending", "Ever attended", "Never attended"]
    out = []
    for cat, vals in zip(ORDER_6, rows):
        for s, sex in enumerate(["Male", "Female"]):
            for c, col in enumerate(cols):
                out.append({"table": "A3.2", "pdf_page": 163, "printed_page": 132, "category": cat,
                            "sex": sex, "status": col, "percent": vals[s * 3 + c],
                            "base_population": "population aged 5+ (not stated in table; same layout as A3.1 whose Total matches)"})
    for cat in ORDER_9[6:]:
        checks.append(f"Table A3.2 does not print a row for '{cat}' - left blank, not estimated.")
    return pd.DataFrame(out)


def table_a4_2(pdf, checks):
    text = page_text(pdf, 191)
    # the column headers are rotated and unreadable as text; they were read from the page image
    body = text.split("Caste")[-1].split("Wealth quintile")[0]
    rows = numeric_rows(body, 12)
    assert len(rows) == 9, f"Table A4.2: expected 9 rows (8 castes + Total), found {len(rows)}"
    levels = ["No education", "Lower primary", "Basic (1-8)", "Secondary (9-12)",
              "Bachelor and higher", "Others"]
    out = []
    for cat, vals in zip(ORDER_9, rows):
        for s, sex in enumerate(["Male", "Female"]):
            share = vals[s * 6:(s + 1) * 6]
            checks.append(f"Table A4.2 {cat} {sex}: row sums to {sum(share):.1f}%") if abs(sum(share) - 100) > 0.35 else None
            for lv, v in zip(levels, share):
                out.append({"table": "A4.2", "pdf_page": 191, "printed_page": 160, "category": cat,
                            "sex": sex, "attainment_level": lv, "percent": v,
                            "base_population": "population aged 5+ (male/female Total 'No education' = 100 - overall literacy in Table 5.2)"})
    return pd.DataFrame(out)


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    checks = ["NSO, Education and Inclusion in Nepal (National Population and Housing Census 2021, Thematic Report-XVII, 2025)",
              "Section 1.4.1 says only that results are shown for 'eight broad caste categories as classified by the NPHC 2021'. "
              "It gives no list of member groups, so the crosswalk is derived from NSO's census Table 102 (see 02_crosswalk.py).",
              "Table 5.2 title: 'Literacy rates (in %) for different age groups by caste/ethnicity and sex, 2021'. "
              "Age bands as printed: Adult (18+), Adolescent (10-19), Child (<18), Overall (5+). Source line: NPHC 2021.",
              "Age bands OVERLAP: Adolescent (10-19) and Child (<18) share ages 10-17, and Adult (18+) and Adolescent share age 18-19. "
              "They are different age bases and are never mixed in one comparison.",
              "Table A3.2 title: 'School attendance by province and caste, wealth and by sex, %' - the table prints caste rows only (no province rows).",
              "Table A4.2 title: 'Distribution of schooling attainment levels by caste, wealth, and sex, (in percentage)'. "
              "Levels: No education, Lower primary, Basic (1-8), Secondary (9-12), Bachelor and higher, Others.",
              "Base population for attainment (A4.2): everyone aged 5+, including children still in school. "
              "So secondary/higher shares are NOT 'completed' shares for adults: a 5-17 year old counts in the denominator.",
              ""]
    with pdfplumber.open(NSO_PDF) as pdf:
        t52 = table_5_2(pdf, checks)
        a32 = table_a3_2(pdf, checks)
        a42 = table_a4_2(pdf, checks)

    # Total row cross-check against Table 5.1 'Total' (national 5+: 83.6 / 69.4 / 76.2)
    tot = t52[(t52.category == "Total") & (t52.age_band == "Overall")].set_index("sex").literacy_rate
    assert (tot["Male"], tot["Female"], tot["Both"]) == (83.6, 69.4, 76.2), "Table 5.2 Total should equal 83.6 / 69.4 / 76.2"
    checks.append("Check passed: Table 5.2 Total (5+) = 83.6 / 69.4 / 76.2, the national rates Phase 1 recalculated from the census.")

    t52.to_csv(PROCESSED / "nso_t5_2_literacy_by_age.csv", index=False, encoding="utf-8-sig")
    a32.to_csv(PROCESSED / "nso_a3_2_school_attendance.csv", index=False, encoding="utf-8-sig")
    a42.to_csv(PROCESSED / "nso_a4_2_attainment.csv", index=False, encoding="utf-8-sig")
    (PROCESSED / "nso_extraction_checks.txt").write_text("\n".join(checks), encoding="utf-8")
    for name, d in [("Table 5.2", t52), ("Table A3.2", a32), ("Table A4.2", a42)]:
        print(f"{name}: {len(d)} values")
    print("\n".join(checks))


if __name__ == "__main__":
    main()
