"""Step 1 - extract three tables from NSO "Education and Inclusion in Nepal" (2025).

Writes tidy CSVs to data/processed/ (one row per number, with report page and
table number so every figure can be traced back to the PDF):
  nso_t5_2_literacy_by_age.csv       Table 5.2  (PDF pages 92-93, printed pages 61-62)
  nso_a3_2_school_attendance.csv     Table A3.2 (PDF page 163, printed page 132)
  nso_a4_2_attainment.csv            Table A4.2 (PDF page 191, printed page 160)
  nso_extraction_checks.txt          title, age bands, base population and checks
  nso_age_column_audit.csv           national rates for each age group in every place the report prints them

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
    bands = [("Adult", "18+ years"), ("Adolescent", "10-19 years (as labelled; see qa_flag)"),
             ("Child", "<18 years (ages 5-17: literacy is asked from age 5)"), ("Overall", "5+ years")]
    out = []
    for cat, vals in zip(ORDER_9, rows):
        for b, (band, age_def) in enumerate(bands):
            for s, sex in enumerate(["Male", "Female", "Both"]):
                out.append({"table": "5.2", "pdf_page": 92 if cat in ORDER_9[:4] else 93,
                            "printed_page": 61 if cat in ORDER_9[:4] else 62,
                            "category": cat, "age_band": band, "age_definition": age_def,
                            "sex": sex, "literacy_rate": vals[b * 3 + s],
                            "base_population": {"Adult": "people aged 18+", "Adolescent": "people aged 10-19 (as labelled)",
                                                    "Child": "people aged 5-17", "Overall": "people aged 5+"}[band]})
    df = pd.DataFrame(out)

    piv = df.pivot_table(index=["category", "sex"], columns="age_band", values="literacy_rate")
    same = int((piv["Child"] == piv["Adolescent"]).sum())
    checks.append(f"Table 5.2: the printed 'Adolescent (10-19)' column equals the 'Child (<18)' column in {same} of {len(piv)} category-sex cells. "
                  "Its Total row (94.3 / 93.9 / 94.1) is the national CHILD rate (Table A2.4, Figure 5.1), not the adolescent rate "
                  "(96.3 / 95.5 / 95.9: Table A2.2, Figure 5.1, Table 5.3). Conclusion: the Adolescent column in Table 5.2 is a copy of the Child "
                  "column and is NOT usable. The Child column is probably the true Child (<18) data (see nso_age_column_audit.csv). "
                  "Adolescent literacy by caste is not published as a table; only approximate figures for 3 categories are quoted in the text on PDF page 93.")
    df["qa_flag"] = ""
    df.loc[df.age_band == "Adolescent", "qa_flag"] = (
        "NOT USABLE: identical to the Child column in every row; its Total row is the national child rate, not the adolescent rate")
    df.loc[df.age_band == "Child", "qa_flag"] = (
        "Probably the true Child (<18) values: Total row matches Table A2.4 and Figure 5.1. Category rows cannot be checked against a second table")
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


def total_rows(text: str, width: int) -> list:
    """All lines that start with 'Total' and end with `width` numbers."""
    out = []
    for line in text.splitlines():
        tokens = line.split()
        if tokens and tokens[0] == "Total" and len(tokens) == width + 1 and all(NUM.match(t) for t in tokens[1:]):
            out.append([float(t) for t in tokens[1:]])
    return out


def age_audit(pdf, t52) -> pd.DataFrame:
    """National rates for each age group, wherever the report prints them (values parsed from the PDF)."""
    rows = []

    def add(source, page, group, vals, note=""):
        rows.append({"source": source, "pdf_page": page, "printed_page": page - 31, "age_group_as_labelled": group,
                     "male": vals[0], "female": vals[1], "both": vals[2], "note": note})

    groups12 = ["Adult 18+", "Adolescent 10-19", "Child <18", "Overall 5+"]
    for src, page, idx in [("Table 5.1 Total row", 92, 0), ("Table 5.3 Total row", 95, 0), ("Table 5.4 Total row", 95, 1)]:
        v = total_rows(page_text(pdf, page), 12)[idx]
        for g, i in zip(groups12, range(0, 12, 3)):
            add(src, page, g, v[i:i + 3])
    for g, band in [("Adult 18+", "Adult"), ("Adolescent 10-19", "Adolescent"), ("Child <18", "Child"), ("Overall 5+", "Overall")]:
        v = t52[(t52.category == "Total") & (t52.age_band == band)].set_index("sex").literacy_rate
        add("Table 5.2 Total row", 93, g, [v["Male"], v["Female"], v["Both"]])
    for src, page, g in [("Table A2.2 (district annex) Total", 119, "Adolescent 10-19"), ("Table A2.3 (district annex) Total", 121, "Adult 18+"),
                         ("Table A2.4 (district annex) Total", 124, "Child <18"), ("Table A2.1 (district annex) Total", 117, "Overall 5+")]:
        row = total_rows(page_text(pdf, page), 4)[0] if page != 119 else total_rows(page_text(pdf, page), 4)[0]
        add(src, page, g, row[:3], "annex tables give the national rate for exactly one age group")
    for g, v in [("Adult 18+", (79.0, 60.7)), ("Child <18", (94.3, 93.9)), ("Adolescent 10-19", (96.3, 95.5))]:
        add("Figure 5.1, 2021 bars (read from the chart image)", 91, g, [v[0], v[1], float("nan")], "bar labels")
    a = pd.DataFrame(rows)
    a["agrees_with_annex_table"] = ""
    ref = a[a.source.str.contains("district annex")].set_index("age_group_as_labelled")
    for i, r in a.iterrows():
        if "annex" in r.source or "Figure" in r.source: continue
        if r.age_group_as_labelled in ref.index:
            x = ref.loc[r.age_group_as_labelled]
            same_m, same_f = abs(r.male - x.male) < 0.05, abs(r.female - x.female) < 0.05
            a.loc[i, "agrees_with_annex_table"] = "yes" if (same_m and same_f) else f"NO (annex: {x.male}/{x.female})"
    return a


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    checks = ["NSO, Education and Inclusion in Nepal (National Population and Housing Census 2021, Thematic Report-XVII, 2025)",
              "Section 1.4.1 says only that results are shown for 'eight broad caste categories as classified by the NPHC 2021'. "
              "It gives no list of member groups, so the crosswalk is derived from NSO's census Table 102 (see 02_crosswalk.py).",
              "Table 5.2 title: 'Literacy rates (in %) for different age groups by caste/ethnicity and sex, 2021'. "
              "Age bands as printed: Adult (18+), Adolescent (10-19), Child (<18), Overall (5+). Source line: NPHC 2021.",
              "Age bases printed: Adult (18+), Adolescent (10-19), Child (<18), Overall (5+). Adolescent overlaps both others, so it is never mixed with them. "
              "Adult (18+) and Child (<18, in practice 5-17) do not overlap and together make up Overall (5+).",
              "Table A3.2 title: 'School attendance by province and caste, wealth and by sex, %' - the table prints caste rows only (no province rows).",
              "Table A4.2 title: 'Distribution of schooling attainment levels by caste, wealth, and sex, (in percentage)'. "
              "Levels: No education, Lower primary, Basic (1-8), Secondary (9-12), Bachelor and higher, Others.",
              "Base population for attainment (A4.2): everyone aged 5+ (its Total 'No education' = 100 - overall literacy in Table 5.2). "
              "NSO (PDF p.70): 'The census records information on the current grade level for those who are still attending school and the highest grade "
              "completed for those who are not.' So a child now in grade 9 counts as 'Secondary'. NSO itself focuses attainment analysis on ages 15+ for this reason.",
              ""]
    with pdfplumber.open(NSO_PDF) as pdf:
        t52 = table_5_2(pdf, checks)
        a32 = table_a3_2(pdf, checks)
        a42 = table_a4_2(pdf, checks)

    # Total row cross-check against Table 5.1 'Total' (national 5+: 83.6 / 69.4 / 76.2)
    tot = t52[(t52.category == "Total") & (t52.age_band == "Overall")].set_index("sex").literacy_rate
    assert (tot["Male"], tot["Female"], tot["Both"]) == (83.6, 69.4, 76.2), "Table 5.2 Total should equal 83.6 / 69.4 / 76.2"
    checks.append("Check passed: Table 5.2 Total (5+) = 83.6 / 69.4 / 76.2, the national rates Phase 1 recalculated from the census.")

    with pdfplumber.open(NSO_PDF) as pdf:
        audit = age_audit(pdf, t52)
    audit.to_csv(PROCESSED / "nso_age_column_audit.csv", index=False, encoding="utf-8-sig")
    print(audit[["source", "pdf_page", "age_group_as_labelled", "male", "female", "both", "agrees_with_annex_table"]].to_string(index=False))

    # does the printed Child column behave like a real child column?  overall = w*child + (1-w)*adult, w = child share of the 5+ population
    pv = t52[t52.sex.isin(["Male", "Female"])].pivot_table(index=["category", "sex"], columns="age_band", values="literacy_rate")
    w = ((pv["Overall"] - pv["Adult"]) / (pv["Child"] - pv["Adult"]))
    checks.append(f"Consistency test of the Child column: the implied child share of each category's 5+ population is {w.min():.2f} to {w.max():.2f} "
                  f"(median {w.median():.2f}; Nepal total {w[('Total','Male')]:.2f} male / {w[('Total','Female')]:.2f} female). "
                  "That is plausible for ages 5-17 and higher for the Madhesh and religious groups. If the Child column were wrong this would not hold. "
                  "This supports, but does not prove, that the Child column is the real child data.")
    t52.to_csv(PROCESSED / "nso_t5_2_literacy_by_age.csv", index=False, encoding="utf-8-sig")
    a32.to_csv(PROCESSED / "nso_a3_2_school_attendance.csv", index=False, encoding="utf-8-sig")
    a42.to_csv(PROCESSED / "nso_a4_2_attainment.csv", index=False, encoding="utf-8-sig")
    (PROCESSED / "nso_extraction_checks.txt").write_text("\n".join(checks), encoding="utf-8")
    for name, d in [("Table 5.2", t52), ("Table A3.2", a32), ("Table A4.2", a42)]:
        print(f"{name}: {len(d)} values")
    print("\n".join(checks))


if __name__ == "__main__":
    main()
