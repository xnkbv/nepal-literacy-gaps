"""Stage 2 - Transform.

Turns the extracted census tables into tidy tables:
one row per unit x sex, with population 5+, literate count and literacy rate.
Checks them with asserts and saves them as CSVs in data/processed/.

Part 2 adds caste groups by area (from caste Table 34): group x province,
group x district, cluster x province x belt, and a shortfall log for groups
whose area rows add up short of Nepal.

Literate = "Read & Write" only, the same definition NSO uses for its
published rates (read-only and not-stated people stay in the denominator).
"""
import pandas as pd

from common import EXTRACTED, PROCESSED, RATE_TOLERANCE, SMALL_GROUP_THRESHOLD

SEXES = ["Total", "Male", "Female"]

CLUSTERS = [
    "Hill Brahmin", "Hill Chhetri", "Madhesi Brahmin/Rajput", "Madhesi other castes",
    "Hill Dalit", "Madhesi Dalit", "Newar", "Mountain/Hill Janajati",
    "Tarai Janajati", "Muslim", "Others",
]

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


# ---------- Caste/ethnic groups by area (Part 2) ----------
ALL_CASTE = "All caste"
SHORTFALL_FLAG_PCT = 1.0  # flag groups whose area rows fall short of Nepal by more than this

# Area levels of caste Table 34 to keep. "local" (municipalities, including the
# institutional rows) can be added here later; load_caste_areas already reads it.
CASTE_AREA_LEVELS = ["province", "district"]


def load_caste_areas(levels: list) -> pd.DataFrame:
    """Caste Table 34 in long form: one row per area x caste group x sex.

    The level comes from the codes: province 0 = Nepal, district 0 = province,
    local level 0 = district, anything else = local level.
    """
    raw = pd.read_csv(EXTRACTED / "Indv76_LiteracyStatusByCaste.csv", dtype=str)
    codes = raw[["Code | prov", "Code | dist", "Code | gapa"]].apply(pd.to_numeric)
    level = pd.Series("local", index=raw.index)
    level[codes["Code | gapa"] == 0] = "district"
    level[codes["Code | dist"] == 0] = "province"
    level[codes["Code | prov"] == 0] = "nepal"

    keep = level.isin(levels)
    raw, codes, level = raw[keep], codes[keep], level[keep]

    parts = []
    for prefix, sex in CASTE_SEX_PREFIX.items():
        parts.append(pd.DataFrame({
            "level": level.values,
            "province_code": codes["Code | prov"].values,
            "district_code": codes["Code | dist"].values,
            "local_code": codes["Code | gapa"].values,
            "caste_group": raw["Caste Name"].values,
            "sex": sex,
            "pop_5plus": pd.to_numeric(raw[f"{prefix} | Total"]).values,
            "literate": pd.to_numeric(raw[f"{prefix} | Read & WRite"]).values,
        }))
    df = pd.concat(parts, ignore_index=True)
    # An area can have nobody of one sex in a group: leave that rate empty
    df["literacy_rate"] = (100 * df["literate"] / df["pop_5plus"]).where(df["pop_5plus"] > 0)
    return df


def add_group_share(df: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """share_of_group_pop = this area's % of the group's national 5+ population (same sex)."""
    national = groups.set_index(["caste_group", "sex"])["pop_5plus"]
    keys = pd.MultiIndex.from_frame(df[["caste_group", "sex"]])
    denominator = national.reindex(keys).to_numpy()
    df["share_of_group_pop"] = 100 * df["pop_5plus"] / pd.Series(denominator, index=df.index).where(denominator > 0)
    return df


def caste_area_tables(caste_areas, groups, caste_lookup, district_lookup, national) -> dict:
    """Group x province, group x district and cluster x province x belt tables."""
    clusters = caste_lookup[["caste_group", "cluster"]]
    provinces = district_lookup[["province_code", "province"]].drop_duplicates()
    districts = district_lookup[["district_code", "district", "province_code", "province",
                                 "ecological_belt", "is_kathmandu_valley"]].copy()
    districts["belt_group"] = districts["ecological_belt"].where(
        ~districts["is_kathmandu_valley"], "Kathmandu Valley")
    counts = ["sex", "pop_5plus", "literate", "literacy_rate"]

    in_groups = caste_areas[caste_areas["caste_group"] != ALL_CASTE]

    prov = in_groups[in_groups["level"] == "province"][["province_code", "caste_group"] + counts]
    prov = (prov.merge(provinces, on="province_code", how="left", validate="many_to_one")
                .merge(clusters, on="caste_group", how="left", validate="many_to_one"))
    prov = add_group_share(prov, groups)
    prov = sort_sexes(prov[["province_code", "province", "caste_group", "cluster"] + counts
                           + ["share_of_group_pop"]], ["province_code", "caste_group"])

    dist = in_groups[in_groups["level"] == "district"][["district_code", "caste_group"] + counts]
    dist = (dist.merge(districts, on="district_code", how="left", validate="many_to_one")
                .merge(clusters, on="caste_group", how="left", validate="many_to_one"))
    dist = add_group_share(dist, groups)
    dist = sort_sexes(dist[["district_code", "district", "province_code", "province",
                            "ecological_belt", "belt_group", "is_kathmandu_valley",
                            "caste_group", "cluster"] + counts + ["share_of_group_pop"]],
                      ["district_code", "caste_group"])

    keys = ["cluster", "province_code", "province", "belt_group"]
    cluster_pb = add_metrics(aggregate(dist, keys), keys, national)
    cluster_pb = sort_sexes(cluster_pb, keys)

    return {"group_province": prov, "group_district": dist, "cluster_province_belt": cluster_pb}


def shortfall_table(caste_areas, groups, caste_lookup) -> pd.DataFrame:
    """National 5+ population of each group vs. the sum of its area rows (both sexes).

    NSO folds very small counts in an area into "Others, Foreigners & Not Stated",
    so small groups add up short and that row adds up long.
    """
    total = caste_areas[(caste_areas["sex"] == "Total") & (caste_areas["caste_group"] != ALL_CASTE)]
    out = groups[groups["sex"] == "Total"][["caste_group", "cluster", "pop_5plus"]]
    out = out.rename(columns={"pop_5plus": "national_pop_5plus"}).set_index("caste_group")
    pct_cols = []
    for level in CASTE_AREA_LEVELS:
        summed = total[total["level"] == level].groupby("caste_group")["pop_5plus"].sum()
        out[f"{level}_sum"] = summed.reindex(out.index).fillna(0).astype(int)
        out[f"{level}_shortfall"] = out["national_pop_5plus"] - out[f"{level}_sum"]
        out[f"{level}_shortfall_pct"] = 100 * out[f"{level}_shortfall"] / out["national_pop_5plus"]
        pct_cols.append(f"{level}_shortfall_pct")
    out["flag_over_1pct"] = (out[pct_cols] > SHORTFALL_FLAG_PCT).any(axis=1)
    return out.reset_index().sort_values(pct_cols[-1], ascending=False).reset_index(drop=True)


# ---------- Validation ----------
def counts_by_sex(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("sex")[["pop_5plus", "literate"]].sum().loc[SEXES]


def validate(tables: dict, caste_total: pd.DataFrame, nso_provinces: pd.DataFrame):
    """Stop with an error if anything doesn't add up."""
    national = tables["national"].set_index("sex")[["pop_5plus", "literate"]].loc[SEXES]

    # Totals match the national figures
    for name in ["district", "province", "province_belt", "cluster", "group"]:
        assert counts_by_sex(tables[name]).equals(national), f"{name} does not add up to Nepal"
    caste_nepal = caste_total.set_index("sex")[["pop_5plus", "literate"]].loc[SEXES]
    assert caste_nepal.equals(national), "caste file and district file disagree on Nepal"

    ours = tables["province"].set_index(["province_code", "sex"])[["pop_5plus", "literate"]]
    assert ours.sort_index().equals(nso_provinces.sort_index()), \
        "provinces added up from districts differ from NSO province rows"

    # Rates between 0 and 100
    for name, df in tables.items():
        assert df["literacy_rate"].between(0, 100).all(), f"{name} has a rate outside 0-100"

    # Nothing unmapped
    districts, groups = tables["district"], tables["group"]
    assert districts["district"].notna().all(), "a district is missing from district_lookup.csv"
    assert districts["district_code"].nunique() == 77, "expected 77 districts"
    assert districts["province"].nunique() == 7, "expected 7 provinces"
    assert groups["cluster"].notna().all(), "a caste group is missing from caste_cluster_lookup.csv"
    assert set(groups["cluster"]) <= set(CLUSTERS), \
        f"unknown cluster name(s): {set(groups['cluster']) - set(CLUSTERS)}"

    # Every table has exactly one row per unit x sex
    for name, df in tables.items():
        assert set(df["sex"]) == set(SEXES), f"{name} is missing a sex"


def validate_caste_areas(caste_areas: pd.DataFrame, area_tables: dict, tables: dict) -> dict:
    """Stop with an error if the caste-by-area tables don't add up. Returns check counts."""
    results = {}
    value_cols = ["pop_5plus", "literate"]
    part1 = {"province": (tables["province"], "province_code"),
             "district": (tables["district"], "district_code")}

    for level in CASTE_AREA_LEVELS:
        code = f"{level}_code"
        rows = caste_areas[caste_areas["level"] == level]
        all_caste = rows[rows["caste_group"] == ALL_CASTE].set_index([code, "sex"])[value_cols]
        summed = (rows[rows["caste_group"] != ALL_CASTE]
                  .groupby([code, "sex"])[value_cols].sum())
        diff = (summed.reindex(all_caste.index) - all_caste).abs().to_numpy().sum()
        assert diff == 0, f"{level}: groups do not add up to 'All caste' (off by {diff})"

        # Each area's 'All caste' total equals the Part 1 total from census Table 17
        reference, key = part1[level]
        reference = reference.set_index([key, "sex"])[value_cols]
        assert all_caste.sort_index().equals(reference.sort_index()), \
            f"{level}: caste 'All caste' totals differ from Table 17"
        results[level] = (all_caste.index.get_level_values(0).nunique(), len(all_caste))

    national = tables["national"].set_index("sex")[value_cols].loc[SEXES]
    for name in ["group_district", "cluster_province_belt"]:
        assert counts_by_sex(area_tables[name]).equals(national), f"{name} does not add up to Nepal"

    for name, df in area_tables.items():
        if "cluster" in df:
            assert df["cluster"].notna().all(), f"{name}: a group has no cluster"
            assert set(df["cluster"]) <= set(CLUSTERS), f"{name}: unknown cluster name"
        rate = df["literacy_rate"]
        assert rate.dropna().between(0, 100).all(), f"{name} has a rate outside 0-100"
        assert (rate.isna() == (df["pop_5plus"] == 0)).all(), f"{name}: rate missing where pop > 0"
        if "share_of_group_pop" in df:
            share = df.groupby(["caste_group", "sex"])["share_of_group_pop"].sum()
            # areas can add up past 100% only for the row that receives NSO's folded counts
            over = share[share > 100 + 1e-9].index.get_level_values(0).unique()
            assert set(over) <= {"Others, Foreigners & Not Stated"}, f"{name}: shares over 100%"
    return results


def main():
    district_lookup = pd.read_csv(PROCESSED / "district_lookup.csv")
    caste_lookup = pd.read_csv(PROCESSED / "caste_cluster_lookup.csv")
    area = load_area_counts()

    districts = district_table(area, district_lookup)
    national = national_table(area)
    groups, caste_total = caste_table(caste_lookup)
    tables = build_tables(districts, groups, national)

    nso_provinces = tidy_counts(area[(area["prov"] > 0) & (area["dist"] == 0)],
                                "prov", "province_code")
    nso_provinces = nso_provinces.set_index(["province_code", "sex"])[["pop_5plus", "literate"]]

    validate(tables, caste_total, nso_provinces)
    print("All validation checks passed.")

    group = tables["group"]
    mismatches = group[group["rate_mismatch"]]
    print(f"Rates more than {RATE_TOLERANCE} points from NSO's published rate: {len(mismatches)}")
    if len(mismatches):
        print(mismatches[["caste_group", "sex", "literacy_rate", "published_rate"]].to_string(index=False))
    print(f"Small groups (under {SMALL_GROUP_THRESHOLD:,} aged 5+): "
          f"{group.loc[group['sex'] == 'Total', 'small_group'].sum()} of 143")
    print()

    for name, df in tables.items():
        path = PROCESSED / f"literacy_{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"Saved data/processed/{path.name}: {len(df)} rows")

    # ----- Part 2: caste groups by province and district -----
    caste_areas = load_caste_areas(CASTE_AREA_LEVELS)
    area_tables = caste_area_tables(caste_areas, tables["group"], caste_lookup,
                                    district_lookup, national)
    checked = validate_caste_areas(caste_areas, area_tables, tables)
    print()
    print("Caste-by-area checks passed:")
    for level, (areas, rows) in checked.items():
        print(f"  {level}: groups add up to 'All caste' in all {areas} areas x 3 sexes "
              f"({rows} totals), and those totals match Table 17")
    print("  group x district and cluster x province x belt add up to Nepal for each sex")

    shortfall = shortfall_table(caste_areas, tables["group"], caste_lookup)
    flagged = shortfall[shortfall["flag_over_1pct"]]
    print(f"Groups whose area rows fall short of Nepal by more than {SHORTFALL_FLAG_PCT}%: "
          f"{len(flagged)} of {len(shortfall)}")
    print()

    outputs = {f"literacy_{name}": df for name, df in area_tables.items()}
    outputs["small_group_shortfall"] = shortfall
    for name, df in outputs.items():
        path = PROCESSED / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"Saved data/processed/{path.name}: {len(df)} rows")


if __name__ == "__main__":
    main()