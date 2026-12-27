"""Step 3 - education ladder and generational check, by NSO caste category and sex.

Reads the tables made by 01_extract_nso_tables.py and 02_crosswalk.py and writes to data/processed/:
  education_ladder.csv         literacy -> secondary or above -> bachelor and higher, by category and sex
  generational_gap.csv         literacy by age band, with the gap from the highest category and the female-male gap
  generational_gap_change.csv  how each category's gap from the highest changes between two age bands
  missing_or_excluded_values.csv  every number that is blank or deliberately not used, and why

Rules followed here
  * Every rate is copied from the NSO report or is a sum of printed shares (flagged `derived`). Nothing is estimated.
  * Male and female are always separate rows.
  * A rate is only compared with rates on the same age base (same band, same sex).
  * Age bands are different people in one census (generations), not the same people followed over time.
"""
import pandas as pd

from common import PROCESSED, NSO_CATEGORIES

NAMED = list(NSO_CATEGORIES)[:7]          # the 7 identifiable categories
RESIDUAL = "Others, Foreigners & Not Stated"
ALL9 = list(NSO_CATEGORIES) + ["Total"]


def gap_from_highest(df: pd.DataFrame, group_cols: list, value_col: str) -> pd.DataFrame:
    """Add highest_category / highest_value / gap_from_highest_pp (highest minus this row; positive = behind).

    The highest is taken among the 7 named categories only: 'Others, foreigners & not stated' is a
    mixed residual and 'Total' is the national average, so neither can be the benchmark.
    """
    named = df[df.category.isin(NAMED)]
    idx = named.groupby(group_cols)[value_col].idxmax()
    top = named.loc[idx, group_cols + ["category", value_col]].rename(
        columns={"category": "highest_category", value_col: "highest_value"})
    out = df.merge(top, on=group_cols, how="left")
    out["gap_from_highest_pp"] = (out["highest_value"] - out[value_col]).round(1)
    return out


def main():
    t52 = pd.read_csv(PROCESSED / "nso_t5_2_literacy_by_age.csv")
    a42 = pd.read_csv(PROCESSED / "nso_a4_2_attainment.csv")
    missing = []

    # ================= EDUCATION LADDER =================
    lit = t52[(t52.age_band == "Overall") & (t52.sex.isin(["Male", "Female"]))]
    lit = lit.rename(columns={"literacy_rate": "percent"})
    rows = [dict(category=r.category, sex=r.sex, step_order=1, step="Literate (can read and write)",
                 percent=r.percent, denominator="All people aged 5+", source="Table 5.2, Overall (5+)",
                 pdf_page=r.pdf_page, derived=False,
                 note="Published rate") for r in lit.itertuples()]

    pv = a42.pivot_table(index=["category", "sex"], columns="attainment_level", values="percent").reset_index()
    for _, r in pv.iterrows():
        sec, high = r["Secondary (9-12)"], r["Bachelor and higher"]
        rows.append(dict(category=r["category"], sex=r["sex"], step_order=2,
                         step="Secondary or higher (highest level reached: grades 9-12, bachelor or higher)",
                         percent=round(sec + high, 1), denominator="All people aged 5+", source="Table A4.2: Secondary + Bachelor and higher",
                         pdf_page=191, derived=True,
                         note="Sum of two printed shares, so can differ from the true figure by up to 0.1. Children aged 5-17 are in the denominator."))
        rows.append(dict(category=r["category"], sex=r["sex"], step_order=3,
                         step="Bachelor and higher (highest level reached)",
                         percent=high, denominator="All people aged 5+", source="Table A4.2, Bachelor and higher",
                         pdf_page=191, derived=False,
                         note="Published share. Children aged 5-17 are in the denominator."))
    ladder = pd.DataFrame(rows)
    ladder = ladder[ladder.sex.isin(["Male", "Female"])]

    # sanity: both sources describe the same universe -> 'No education' + literate should be about 100
    chk = lit.merge(pv[["category", "sex", "No education"]], on=["category", "sex"])
    chk["sum"] = chk["percent"] + chk["No education"]
    worst = chk.loc[(chk["sum"] - 100).abs().idxmax()]
    print(f"Consistency check (literate % + 'No education' %, should be ~100): worst case "
          f"{worst['category']} {worst['sex']} = {worst['sum']:.1f}")
    assert (chk["sum"] - 100).abs().max() <= 0.6, "Table 5.2 and A4.2 may not share the same base"

    ladder = gap_from_highest(ladder, ["sex", "step_order"], "percent")
    ladder["is_named_category"] = ladder.category.isin(NAMED)
    ladder = ladder.sort_values(["step_order", "sex", "category"]).reset_index(drop=True)
    ladder.to_csv(PROCESSED / "education_ladder.csv", index=False, encoding="utf-8-sig")

    # ================= GENERATIONAL GAP =================
    use = t52[t52.age_band.isin(["Adult", "Adolescent", "Overall"])].copy()
    use = use.rename(columns={"literacy_rate": "literacy_rate_pct"})
    use = gap_from_highest(use, ["age_band", "sex"], "literacy_rate_pct")
    wide = use.pivot_table(index=["category", "age_band"], columns="sex", values="literacy_rate_pct").reset_index()
    wide["female_minus_male_pp"] = (wide["Female"] - wide["Male"]).round(1)
    use = use.merge(wide[["category", "age_band", "female_minus_male_pp"]], on=["category", "age_band"])
    use["is_named_category"] = use.category.isin(NAMED)
    use["base_population"] = use["base_population"].str.replace("population aged ", "People aged ")
    cols = ["category", "is_named_category", "age_band", "age_definition", "sex", "literacy_rate_pct",
            "highest_category", "highest_value", "gap_from_highest_pp", "female_minus_male_pp",
            "base_population", "pdf_page", "qa_flag"]
    gen = use[cols].rename(columns={"highest_value": "highest_category_rate_pct"})
    order = {"Adult": 0, "Overall": 1, "Adolescent": 2}
    gen = gen.sort_values(["category", "sex", "age_band"], key=lambda s: s.map(order) if s.name == "age_band" else s)
    gen.to_csv(PROCESSED / "generational_gap.csv", index=False, encoding="utf-8-sig")

    # change in gap between the two generational bands (each gap is within its own band, so the bases are not mixed)
    ch = gen[gen.age_band.isin(["Adult", "Adolescent"]) & gen.sex.isin(["Male", "Female"])]
    ch = ch.pivot_table(index=["category", "sex"], columns="age_band", values=["literacy_rate_pct", "gap_from_highest_pp"])
    ch.columns = [f"{v}|{b}" for v, b in ch.columns]          # name each column from its own label, never by position
    ch = ch.rename(columns={"literacy_rate_pct|Adult": "rate_adult_18plus_pct",
                            "literacy_rate_pct|Adolescent": "rate_adolescent_10_19_pct",
                            "gap_from_highest_pp|Adult": "gap_adult_18plus_pp",
                            "gap_from_highest_pp|Adolescent": "gap_adolescent_10_19_pp"}).reset_index()
    ch["change_in_gap_pp"] = (ch.gap_adolescent_10_19_pp - ch.gap_adult_18plus_pp).round(1)
    ch["is_named_category"] = ch.category.isin(NAMED)
    ch = ch[["category", "is_named_category", "sex", "rate_adult_18plus_pct", "rate_adolescent_10_19_pct",
             "gap_adult_18plus_pp", "gap_adolescent_10_19_pp", "change_in_gap_pp"]]
    ch.to_csv(PROCESSED / "generational_gap_change.csv", index=False, encoding="utf-8-sig")

    # ================= MISSING / EXCLUDED =================
    a32_cats = pd.read_csv(PROCESSED / "nso_a3_2_school_attendance.csv").category.unique()
    for c in ALL9:
        if c not in a32_cats:
            missing.append((c, "both", "Table A3.2 school attendance", "Not printed in the report", "Left blank"))
    missing.append(("All categories", "both", "Table 5.2 'Child (<18)' column", "Identical to 'Adolescent (10-19)' in all 27 cells; looks duplicated in the report", "Kept in nso_t5_2 file (flagged), excluded from analysis"))
    missing.append(("All categories", "both", "Adult (18+) vs Adolescent (10-19) at finer age", "Report has no 5-year age bands by caste (A4.3 and A3.3 are national only)", "Not available; no cohort-by-caste series"))
    missing.append(("Others, foreigners & not stated", "both", "Benchmark for gap_from_highest", "Mixed residual group", "Shown, never used as the highest category"))
    missing.append(("All categories", "both", "Adult / adolescent rates in the Phase 1 crosswalk test", "Phase 1 has no caste-by-age counts", "Crosswalk tested on 5+ rates only"))
    pd.DataFrame(missing, columns=["category", "sex", "item", "reason", "treatment"]).to_csv(
        PROCESSED / "missing_or_excluded_values.csv", index=False, encoding="utf-8-sig")

    # ================= PRINT =================
    pd.set_option("display.width", 240, "display.max_columns", 30)
    print("\nLADDER (% of people aged 5+), Male | Female")
    for sex in ["Male", "Female"]:
        w = ladder[ladder.sex == sex].pivot(index="category", columns="step_order", values="percent")
        w.columns = ["Literate", "Secondary+", "Bachelor+"]
        print(sex); print(w.loc[ALL9].to_string())
    print("\nGENERATIONAL: literacy and gap from highest category (pp)")
    print(ch.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
