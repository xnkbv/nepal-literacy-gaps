"""Stage 3 - Load.

1. Save every clean table (and both lookups) into one SQLite database,
   data/processed/literacy.db, with the same names as the CSVs.
2. Export a Power BI star schema to outputs/powerbi/:
     fact_literacy_geography  one row per district x sex (Male, Female)
     fact_literacy_group      one row per caste group x sex (Male, Female)
     dim_geography            one row per district (with map region name)
     dim_group                one row per caste group
     dim_sex                  Male, Female

The facts hold counts only. Totals are Male + Female, and rates are
calculated in Power BI as SUM(literate) / SUM(pop_5plus), so every
province, belt or cluster rate comes from counts.

3. Part 2 (caste/ethnicity) display tables, also in outputs/powerbi/ and
   literacy.db. They are ready-made results, one row per item, with rates
   already calculated from counts in 02_transform.py:
     cluster_literacy         11 clusters (also the cluster dimension)
     group_literacy           every group except the "Others..." leftover row
     cluster_spread           min/median/max group rate inside each cluster
     same_place_comparison    clusters within Madhesh, Koshi and Lumbini Terai
     group_location           where the 10 lowest groups live
     small_groups_appendix    groups under 10,000 with a reliability note
     dim_region               18 province x belt regions (links to dim_geography)
     national_reference       Nepal's total, male and female rates
"""
import sqlite3

import pandas as pd

from common import OUTPUTS, PROCESSED

TABLES = ["national", "district", "province", "province_belt", "cluster", "group"]
PART2_TABLES = ["group_province", "group_district", "cluster_province_belt"]
LOOKUPS = ["district_lookup", "caste_cluster_lookup"]
POWERBI = OUTPUTS / "powerbi"


# ---------- SQLite ----------
def load_sqlite(tables: dict) -> None:
    db_path = PROCESSED / "literacy.db"
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="replace", index=False)

    # Read it back to prove every table arrived complete
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            rows = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            assert rows == len(df), f"{name}: {rows} rows in database, {len(df)} in CSV"
    print(f"Saved data/processed/literacy.db with {len(tables)} tables")


# ---------- Power BI star schema ----------
def check_male_plus_female(df: pd.DataFrame, key: str) -> None:
    """Total rows must equal Male + Female, so dropping them loses nothing."""
    wide = df.pivot_table(index=key, columns="sex", values=["pop_5plus", "literate"], aggfunc="sum")
    for col in ["pop_5plus", "literate"]:
        assert (wide[col]["Male"] + wide[col]["Female"]).equals(wide[col]["Total"]), \
            f"{key}: Male + Female does not equal Total for {col}"


def build_star(district: pd.DataFrame, group: pd.DataFrame) -> dict:
    check_male_plus_female(district, "district_code")
    check_male_plus_female(group, "caste_group")

    dim_sex = pd.DataFrame({"sex_key": [1, 2], "sex": ["Male", "Female"]})

    dim_geography = (district[["district_code", "district", "province_code", "province",
                               "ecological_belt", "belt_group", "is_kathmandu_valley"]]
                     .drop_duplicates()
                     .rename(columns={"district_code": "geography_key"})
                     .sort_values("geography_key"))
    # Map region name, e.g. "Bagmati - Kathmandu Valley" (matches the region map shapes)
    dim_geography["region"] = dim_geography["province"] + " - " + dim_geography["belt_group"]

    dim_group = (group[["caste_group", "cluster", "small_group"]]
                 .drop_duplicates()
                 .sort_values("caste_group")
                 .reset_index(drop=True))
    dim_group.insert(0, "group_key", range(1, len(dim_group) + 1))

    counts = ["pop_5plus", "literate"]
    sex_keys = dim_sex.set_index("sex")["sex_key"]

    fact_geo = district[district["sex"] != "Total"]
    fact_geo = pd.DataFrame({
        "geography_key": fact_geo["district_code"].values,
        "sex_key": fact_geo["sex"].map(sex_keys).values,
        **{c: fact_geo[c].values for c in counts},
    })

    fact_grp = group[group["sex"] != "Total"].merge(dim_group[["group_key", "caste_group"]],
                                                   on="caste_group")
    fact_grp = pd.DataFrame({
        "group_key": fact_grp["group_key"].values,
        "sex_key": fact_grp["sex"].map(sex_keys).values,
        **{c: fact_grp[c].values for c in counts},
    })

    return {
        "fact_literacy_geography": fact_geo,
        "fact_literacy_group": fact_grp,
        "dim_geography": dim_geography,
        "dim_group": dim_group,
        "dim_sex": dim_sex,
    }


def check_star(star: dict, national: pd.DataFrame) -> None:
    nepal = national.set_index("sex")
    for fact in ["fact_literacy_geography", "fact_literacy_group"]:
        df = star[fact]
        for col in ["pop_5plus", "literate"]:
            assert df[col].sum() == nepal.loc["Total", col], f"{fact} {col} does not add up to Nepal"
        assert df["sex_key"].notna().all(), f"{fact} has rows without a sex"
    assert star["fact_literacy_geography"]["geography_key"].isin(
        star["dim_geography"]["geography_key"]).all(), "fact row with unknown district"
    assert star["fact_literacy_group"]["group_key"].isin(
        star["dim_group"]["group_key"]).all(), "fact row with unknown caste group"
    for dim, key in [("dim_geography", "geography_key"), ("dim_group", "group_key"),
                     ("dim_sex", "sex_key")]:
        assert star[dim][key].is_unique, f"{dim} has duplicate keys"


# ---------- Part 2: caste/ethnicity display tables ----------
SMALL_GROUP_THRESHOLD = 10_000
LEFTOVER = "Others, Foreigners & Not Stated"
SAME_PLACE_AREAS = [("Madhesh", "Terai"), ("Koshi", "Terai"), ("Lumbini", "Terai")]
BOTTOM_N = 10
DISPLAY_NOTES = {"Others": "Mixed category: includes Marwadi and unclassified groups"}


def rates_wide(df: pd.DataFrame, keys: list) -> pd.DataFrame:
    """One row per key: total/male/female rate, gender gap and 5+ population."""
    rates = df.pivot_table(index=keys, columns="sex", values="literacy_rate").reset_index()
    total = df[df["sex"] == "Total"][keys + ["pop_5plus", "literate"]]
    out = rates.merge(total, on=keys, validate="one_to_one")
    out = out.rename(columns={"Total": "total_rate", "Male": "male_rate", "Female": "female_rate"})
    out["gender_gap_points"] = out["male_rate"] - out["female_rate"]
    out.columns.name = None
    return out[keys + ["total_rate", "male_rate", "female_rate", "gender_gap_points",
                       "pop_5plus", "literate"]]


def national_reference(national: pd.DataFrame) -> pd.DataFrame:
    return national[["sex", "pop_5plus", "literate", "literacy_rate"]].reset_index(drop=True)


def cluster_literacy(clusters: pd.DataFrame) -> pd.DataFrame:
    out = rates_wide(clusters, ["cluster"]).sort_values("total_rate").reset_index(drop=True)
    out.insert(1, "sort_order", range(1, len(out) + 1))   # 1 = lowest total literacy
    out["display_note"] = out["cluster"].map(DISPLAY_NOTES).fillna("")
    return out


def group_literacy(groups, dim_group, cluster_lit, national) -> pd.DataFrame:
    real = groups[groups["caste_group"] != LEFTOVER]
    out = rates_wide(real, ["caste_group", "cluster"])
    out = dim_group[["group_key", "caste_group"]].merge(out, on="caste_group", validate="one_to_one")
    nepal = national.set_index("sex")["literacy_rate"]
    out["gap_from_national"] = out["total_rate"] - nepal["Total"]
    out["gap_from_cluster"] = out["total_rate"] - out["cluster"].map(
        cluster_lit.set_index("cluster")["total_rate"])
    out["small_group"] = out["pop_5plus"] < SMALL_GROUP_THRESHOLD
    ranked = ~out["small_group"]
    # Ranks among groups of 10,000+: 1 = lowest literacy
    out.loc[ranked, "rank_total_low_first"] = out.loc[ranked, "total_rate"].rank(method="min")
    out.loc[ranked, "rank_female_low_first"] = out.loc[ranked, "female_rate"].rank(method="min")
    for col in ["rank_total_low_first", "rank_female_low_first"]:
        out[col] = out[col].astype("Int64")
    return out.sort_values("total_rate").reset_index(drop=True)


def cluster_spread(group_lit: pd.DataFrame, cluster_lit: pd.DataFrame) -> pd.DataFrame:
    big = group_lit[~group_lit["small_group"]]
    rows = []
    for cluster, df in big.groupby("cluster"):
        df = df.sort_values("total_rate")
        rows.append({
            "cluster": cluster,
            "groups_10k_plus": len(df),
            "min_rate": df["total_rate"].iloc[0],
            "median_rate": df["total_rate"].median(),
            "max_rate": df["total_rate"].iloc[-1],
            "range_points": df["total_rate"].iloc[-1] - df["total_rate"].iloc[0],
            "lowest_group": df["caste_group"].iloc[0],
            "highest_group": df["caste_group"].iloc[-1],
        })
    out = pd.DataFrame(rows).merge(cluster_lit[["cluster", "sort_order"]], on="cluster")
    return out.sort_values("sort_order").reset_index(drop=True)


def dim_region(dim_geography: pd.DataFrame) -> pd.DataFrame:
    out = (dim_geography[["region", "province_code", "province", "belt_group"]]
           .drop_duplicates().sort_values(["province_code", "belt_group"]).reset_index(drop=True))
    out.insert(0, "region_key", range(1, len(out) + 1))
    return out


def same_place_comparison(cluster_pb, province_belt, regions) -> pd.DataFrame:
    """Clusters compared inside the same province x belt, so place is held constant."""
    keys = ["province", "belt_group", "cluster"]
    wide = rates_wide(cluster_pb, keys)
    area = rates_wide(province_belt, ["province", "belt_group"])[
        ["province", "belt_group", "total_rate", "pop_5plus"]].rename(
        columns={"total_rate": "area_total_rate", "pop_5plus": "area_pop_5plus"})
    out = wide.merge(area, on=["province", "belt_group"], validate="many_to_one")
    in_areas = pd.Series(list(zip(out["province"], out["belt_group"]))).isin(SAME_PLACE_AREAS).values
    out = out[in_areas & (out["pop_5plus"] >= SMALL_GROUP_THRESHOLD)]
    out["gap_from_area"] = out["total_rate"] - out["area_total_rate"]
    out["share_of_area_pop"] = 100 * out["pop_5plus"] / out["area_pop_5plus"]
    out = out.merge(regions[["region", "province", "belt_group"]], on=["province", "belt_group"])
    order = {area: i for i, area in enumerate(SAME_PLACE_AREAS)}
    out["area_order"] = [order[(p, b)] for p, b in zip(out["province"], out["belt_group"])]
    out = out.sort_values(["area_order", "total_rate"]).drop(columns="area_order")
    return out[["region", "province", "belt_group", "cluster", "total_rate", "male_rate",
                "female_rate", "gender_gap_points", "gap_from_area", "pop_5plus",
                "share_of_area_pop", "area_total_rate"]].reset_index(drop=True)


def group_location(group_district, group_lit, regions) -> pd.DataFrame:
    """Every province x belt where the 10 lowest-literacy groups (10,000+) live."""
    bottom = group_lit[~group_lit["small_group"]].nsmallest(BOTTOM_N, "total_rate")
    rows = group_district[(group_district["sex"] == "Total")
                          & group_district["caste_group"].isin(bottom["caste_group"])]
    out = (rows.groupby(["caste_group", "province", "belt_group"], as_index=False)
               [["pop_5plus", "literate", "share_of_group_pop"]].sum())
    out = out[out["pop_5plus"] > 0]
    out["literacy_rate_here"] = 100 * out["literate"] / out["pop_5plus"]
    out = out.merge(bottom[["group_key", "caste_group", "cluster", "rank_total_low_first"]],
                    on="caste_group").merge(regions[["region", "province", "belt_group"]],
                                            on=["province", "belt_group"])
    out["location_rank"] = (out.groupby("caste_group")["share_of_group_pop"]
                               .rank(ascending=False, method="first").astype(int))
    out = out.sort_values(["rank_total_low_first", "location_rank"])
    return out[["group_key", "caste_group", "cluster", "rank_total_low_first", "region",
                "province", "belt_group", "location_rank", "share_of_group_pop",
                "pop_5plus", "literacy_rate_here"]].reset_index(drop=True)


def reliability_note(pop: int, district_shortfall_pct: float) -> str:
    notes = ["very small group (under 1,000): a few people move the rate by several points"
             if pop < 1_000 else "small group (under 10,000): use with care"]
    if district_shortfall_pct > 1:
        notes.append(f"NSO folds {district_shortfall_pct:.1f}% of it into 'Others' at district level")
    return "; ".join(notes)


def small_groups_appendix(group_lit: pd.DataFrame, shortfall: pd.DataFrame) -> pd.DataFrame:
    small = group_lit[group_lit["small_group"]].merge(
        shortfall[["caste_group", "district_shortfall_pct"]], on="caste_group", how="left")
    small["reliability_note"] = [reliability_note(p, s) for p, s in
                                 zip(small["pop_5plus"], small["district_shortfall_pct"])]
    return small[["group_key", "caste_group", "cluster", "total_rate", "male_rate",
                  "female_rate", "gender_gap_points", "pop_5plus", "district_shortfall_pct",
                  "reliability_note"]].sort_values("total_rate").reset_index(drop=True)


def build_part2(tables, part2, shortfall, star) -> dict:
    cluster_lit = cluster_literacy(tables["cluster"])
    group_lit = group_literacy(tables["group"], star["dim_group"], cluster_lit, tables["national"])
    regions = dim_region(star["dim_geography"])
    return {
        "cluster_literacy": cluster_lit,
        "group_literacy": group_lit,
        "cluster_spread": cluster_spread(group_lit, cluster_lit),
        "same_place_comparison": same_place_comparison(part2["cluster_province_belt"],
                                                       tables["province_belt"], regions),
        "group_location": group_location(part2["group_district"], group_lit, regions),
        "small_groups_appendix": small_groups_appendix(group_lit, shortfall),
        "dim_region": regions,
        "national_reference": national_reference(tables["national"]),
    }


def check_part2(out: dict, tables: dict, part2: dict, star: dict) -> None:
    clusters, groups = out["cluster_literacy"], out["group_literacy"]
    assert len(clusters) == 11 and clusters["cluster"].is_unique, "expected 11 clusters"
    assert set(star["dim_group"]["cluster"]) <= set(clusters["cluster"]), "dim_group cluster missing"
    assert len(groups) == 142 and LEFTOVER not in set(groups["caste_group"]), "expected 142 groups"
    assert groups["group_key"].isin(star["dim_group"]["group_key"]).all(), "unknown group_key"
    ranked = groups["rank_total_low_first"].dropna()
    assert len(ranked) == (~groups["small_group"]).sum(), "every 10,000+ group needs a rank"
    assert groups.loc[groups["small_group"], "rank_total_low_first"].isna().all(), "small group ranked"

    spread = out["cluster_spread"]
    assert (spread["min_rate"] <= spread["median_rate"]).all() and \
           (spread["median_rate"] <= spread["max_rate"]).all(), "spread out of order"

    # Same place: all clusters in an area (before the 10,000 filter) add up to the area total
    pb = part2["cluster_province_belt"]
    pb = pb[pb["sex"] == "Total"].groupby(["province", "belt_group"])[["pop_5plus", "literate"]].sum()
    area = tables["province_belt"]
    area = area[area["sex"] == "Total"].set_index(["province", "belt_group"])[["pop_5plus", "literate"]]
    assert pb.sort_index().equals(area.sort_index()), "clusters do not add up to area totals"

    location = out["group_location"]
    assert location.groupby("caste_group")["share_of_group_pop"].sum().le(100 + 1e-9).all(), \
        "a group's location shares add up past 100%"
    assert location["caste_group"].nunique() == BOTTOM_N, f"expected {BOTTOM_N} groups"

    assert len(out["small_groups_appendix"]) == groups["small_group"].sum(), "appendix incomplete"
    regions = out["dim_region"]
    assert regions["region"].is_unique and set(regions["region"]) == set(star["dim_geography"]["region"])
    for name, df in out.items():
        for col in [c for c in df.columns if c.endswith("_rate")]:
            assert df[col].dropna().between(0, 100).all(), f"{name}.{col} outside 0-100"


def main():
    tables = {name: pd.read_csv(PROCESSED / f"literacy_{name}.csv") for name in TABLES}
    lookups = {name: pd.read_csv(PROCESSED / f"{name}.csv") for name in LOOKUPS}

    part2 = {name: pd.read_csv(PROCESSED / f"literacy_{name}.csv") for name in PART2_TABLES}
    shortfall = pd.read_csv(PROCESSED / "small_group_shortfall.csv")

    star = build_star(tables["district"], tables["group"])
    check_star(star, tables["national"])

    display = build_part2(tables, part2, shortfall, star)
    check_part2(display, tables, part2, star)

    load_sqlite({**{f"literacy_{n}": df for n, df in tables.items()},
                 **{f"literacy_{n}": df for n, df in part2.items()},
                 "small_group_shortfall": shortfall, **lookups, **display})

    POWERBI.mkdir(parents=True, exist_ok=True)
    for name, df in {**star, **display}.items():
        df.to_csv(POWERBI / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"Saved outputs/powerbi/{name}.csv: {len(df)} rows")
    print("All load checks passed.")


if __name__ == "__main__":
    main()