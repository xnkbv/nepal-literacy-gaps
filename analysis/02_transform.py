"""Stage 2 - Transform.

Turns the extracted census tables into tidy tables:
one row per unit x sex, with population 5+, literate count and literacy rate.

Literate = "Read & Write" only, the same definition NSO uses for its
published rates (read-only and not-stated people stay in the denominator).
"""
import pandas as pd

from common import EXTRACTED, PROCESSED, RATE_TOLERANCE, SMALL_GROUP_THRESHOLD

SEXES = ["Total", "Male", "Female"]

# Column prefixes in the caste file -> our sex labels
CASTE_SEX_PREFIX = {"Both Sexes": "Total", "Male": "Male", "Female": "Female"}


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


# ---------- Caste/ethnic groups ----------
def caste_table(caste_lookup: pd.DataFrame) -> tuple:
    """National rows of caste Table 34 -> (groups table, 'All caste' total).

    One row per group x sex, with our recalculated rate next to NSO's
    published rate and a flag when they differ by more than RATE_TOLERANCE.
    """
    raw = pd.read_csv(EXTRACTED / "Indv76_LiteracyStatusByCaste.csv", dtype=str)
    raw = raw[raw["Code | prov"] == "0"]                      # Nepal rows only

    parts = []
    for prefix, sex in CASTE_SEX_PREFIX.items():
        parts.append(pd.DataFrame({
            "caste_group": raw["Caste Name"].values,
            "sex": sex,
            "pop_5plus": pd.to_numeric(raw[f"{prefix} | Total"]).values,
            "literate": pd.to_numeric(raw[f"{prefix} | Read & WRite"]).values,
            "published_rate": pd.to_numeric(raw[f"Literacy Rate | {sex}"]).values,
        }))
    df = add_rate(pd.concat(parts, ignore_index=True))

    df["rate_difference"] = (df["literacy_rate"] - df["published_rate"]).abs()
    df["rate_mismatch"] = df["rate_difference"] > RATE_TOLERANCE

    total = df[df["caste_group"] == "All caste"].reset_index(drop=True)
    groups = df[df["caste_group"] != "All caste"]
    groups = groups.merge(caste_lookup, on="caste_group", how="left", validate="many_to_one")
    return groups, total


# ---------- Adding up and derived metrics ----------
def aggregate(df: pd.DataFrame, keys: list) -> pd.DataFrame:
    """Add up counts for each combination of keys and sex, then recalculate
    the rate. Rates are never averaged."""
    out = df.groupby(keys + ["sex"], as_index=False)[["pop_5plus", "literate"]].sum()
    return add_rate(out)


def add_metrics(df: pd.DataFrame, keys: list, national: pd.DataFrame) -> pd.DataFrame:
    """Add gender gap, female-to-male ratio and gap from the national average.

    gender_gap_points   = male rate - female rate (same value on all 3 sex rows)
    female_male_ratio   = female rate / male rate (same value on all 3 sex rows)
    gap_from_national   = this row's rate - Nepal's rate for the same sex
    """
    wide = df.pivot_table(index=keys, columns="sex", values="literacy_rate").reset_index()
    wide["gender_gap_points"] = wide["Male"] - wide["Female"]
    wide["female_male_ratio"] = wide["Female"] / wide["Male"]
    df = df.merge(wide[keys + ["gender_gap_points", "female_male_ratio"]], on=keys, how="left")

    national_rate = national.set_index("sex")["literacy_rate"]
    df["gap_from_national"] = df["literacy_rate"] - df["sex"].map(national_rate)
    return df


def sort_sexes(df: pd.DataFrame, keys: list) -> pd.DataFrame:
    df["sex"] = pd.Categorical(df["sex"], categories=SEXES, ordered=True)
    df = df.sort_values(keys + ["sex"]).reset_index(drop=True)
    df["sex"] = df["sex"].astype(str)
    return df


def build_tables(districts, groups, national) -> dict:
    """All output tables, each one row per unit x sex."""
    # Province x belt, with Kathmandu Valley as its own belt inside Bagmati
    districts["belt_group"] = districts["ecological_belt"].where(
        ~districts["is_kathmandu_valley"], "Kathmandu Valley")

    group_keys = ["caste_group", "cluster"]
    tables = {
        "national": (national, []),
        "district": (districts, ["district_code", "district", "province_code", "province",
                                 "ecological_belt", "belt_group", "is_kathmandu_valley"]),
        "province": (aggregate(districts, ["province_code", "province"]),
                     ["province_code", "province"]),
        "province_belt": (aggregate(districts, ["province_code", "province", "belt_group"]),
                          ["province_code", "province", "belt_group"]),
        "cluster": (aggregate(groups, ["cluster"]), ["cluster"]),
        "group": (groups, group_keys),
    }

    out = {}
    for name, (df, keys) in tables.items():
        if keys:
            df = add_metrics(df, keys, national)
            df = sort_sexes(df, keys)
        else:
            df = df.copy()
            df["gap_from_national"] = 0.0
        out[name] = df

    # Small groups: fewer than SMALL_GROUP_THRESHOLD people aged 5+ (both sexes)
    group = out["group"]
    size = group.loc[group["sex"] == "Total"].set_index("caste_group")["pop_5plus"]
    group["small_group"] = group["caste_group"].map(size) < SMALL_GROUP_THRESHOLD
    return out


def main():
    district_lookup = pd.read_csv(PROCESSED / "district_lookup.csv")
    caste_lookup = pd.read_csv(PROCESSED / "caste_cluster_lookup.csv")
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

    # ----- Caste groups -----
    groups, caste_total = caste_table(caste_lookup)
    print(f"Caste group rows: {len(groups)} (143 groups x 3 sexes = 429)")
    print(f"Groups without a cluster: {groups['cluster'].isna().sum()}")
    print()

    sums = groups.groupby("sex")[["pop_5plus", "literate"]].sum()
    print("Caste groups added up minus national total (should be 0):")
    print((sums - check).loc[SEXES].to_string())
    print()

    print("Caste file 'All caste' row minus district file national total (should be 0):")
    print((caste_total.set_index("sex")[["pop_5plus", "literate"]] - check).loc[SEXES].to_string())
    print()

    has_published = groups["published_rate"].notna()
    print(f"Rows with a published rate: {has_published.sum()} of {len(groups)}")
    print(f"Largest gap between our rate and NSO's: {groups['rate_difference'].max():.6f} points")
    print(f"Rows more than {RATE_TOLERANCE} points apart: {groups['rate_mismatch'].sum()}")
    if (~has_published).any():
        print("Rows with no published rate:")
        print(groups.loc[~has_published, ["caste_group", "sex", "pop_5plus", "literate"]].to_string(index=False))
    print()

    # ----- Aggregates and derived metrics -----
    tables = build_tables(districts, groups, national)
    show = ["sex", "pop_5plus", "literate", "literacy_rate",
            "gender_gap_points", "female_male_ratio", "gap_from_national"]

    # Province totals from added-up districts vs the province rows NSO published
    nso_prov = area[(area["prov"] > 0) & (area["dist"] == 0)]
    nso_prov = tidy_counts(nso_prov, "prov", "province_code").set_index(["province_code", "sex"])
    ours = tables["province"].set_index(["province_code", "sex"])[["pop_5plus", "literate"]]
    print("Provinces added up from districts minus NSO province rows (should be all 0):",
          int((ours - nso_prov[["pop_5plus", "literate"]]).abs().to_numpy().sum()))
    print()

    print("Province (Total rows, sorted by literacy):")
    prov = tables["province"]
    print(prov[prov["sex"] == "Total"].sort_values("literacy_rate", ascending=False)
          [["province"] + show].to_string(index=False))
    print()

    print("Province x belt (Total rows):")
    pb = tables["province_belt"]
    print(pb[pb["sex"] == "Total"][["province", "belt_group"] + show].to_string(index=False))
    print()

    print("Cluster (Total rows, sorted by literacy):")
    cl = tables["cluster"]
    print(cl[cl["sex"] == "Total"].sort_values("literacy_rate", ascending=False)
          [["cluster"] + show].to_string(index=False))
    print()

    grp = tables["group"]
    small = grp[(grp["sex"] == "Total") & grp["small_group"]]
    print(f"Small groups (under {SMALL_GROUP_THRESHOLD:,} people aged 5+): {len(small)} of 143")
    print()
    print("Rows per table:", {name: len(df) for name, df in tables.items()})


if __name__ == "__main__":
    main()