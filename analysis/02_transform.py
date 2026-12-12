"""Stage 2 - Transform.

Turns the extracted census tables into tidy tables:
one row per unit x sex, with population 5+, literate count and literacy rate.

Literate = "Read & Write" only, the same definition NSO uses for its
published rates (read-only and not-stated people stay in the denominator).
"""
import pandas as pd

from common import EXTRACTED, PROCESSED

SEXES = ["Total", "Male", "Female"]


# ---------- Districts ----------
def load_area_counts() -> pd.DataFrame:
    """Census Table 17, all ages 5+ together, with numbers as numbers."""
    raw = pd.read_csv(EXTRACTED / "Indv17_PopulationByLiteracyStatus.csv", dtype=str)
    raw = raw[raw["agegrpname"] == "Total"].copy()
    for col in ["prov", "dist", "gapa", "rowtotal", "a_readwrite"]:
        raw[col] = pd.to_numeric(raw[col])
    return raw


def tidy_counts(rows: pd.DataFrame, code_col: str, out_code: str) -> pd.DataFrame:
    """Pick the code, sex and count columns and give them clear names."""
    return pd.DataFrame({
        out_code: rows[code_col].values,
        "sex": rows["sexname"].values,
        "pop_5plus": rows["rowtotal"].values,
        "literate": rows["a_readwrite"].values,
    })


def add_rate(df: pd.DataFrame) -> pd.DataFrame:
    df["literacy_rate"] = 100 * df["literate"] / df["pop_5plus"]
    return df


def district_table(area: pd.DataFrame, district_lookup: pd.DataFrame) -> pd.DataFrame:
    """One row per district x sex, with province, belt and valley from the lookup."""
    rows = area[(area["dist"] > 0) & (area["gapa"] == 0)]   # district totals only
    df = tidy_counts(rows, "dist", "district_code")
    df = df.merge(district_lookup, on="district_code", how="left", validate="many_to_one")
    return add_rate(df)


def national_table(area: pd.DataFrame) -> pd.DataFrame:
    """Nepal total by sex, kept for validation."""
    rows = area[area["prov"] == 0]
    return add_rate(tidy_counts(rows, "prov", "code").drop(columns="code"))


def main():
    district_lookup = pd.read_csv(PROCESSED / "district_lookup.csv")
    area = load_area_counts()

    districts = district_table(area, district_lookup)
    national = national_table(area)

    print("National total (from the census file):")
    print(national.to_string(index=False))
    print()
    print(f"District rows: {len(districts)} (77 districts x 3 sexes = 231)")
    print(f"Districts without a lookup match: {districts['district'].isna().sum()}")
    print()

    # Do the 77 districts add up to the national total?
    sums = districts.groupby("sex")[["pop_5plus", "literate"]].sum()
    check = national.set_index("sex")[["pop_5plus", "literate"]]
    print("Districts added up minus national total (should be 0):")
    print((sums - check).loc[SEXES].to_string())
    print()
    print("First rows:")
    print(districts.head(6).to_string(index=False))


if __name__ == "__main__":
    main()