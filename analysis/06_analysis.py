"""Stage 6 - Part 2b analysis tables (population aged 5+).

Reads the clean tables from 02_transform.py and 03_load.py and writes, to
outputs/powerbi/ and literacy.db:
  cluster_standardised.csv  observed vs place-standardised literacy per cluster
  theil_decomposition.csv   literacy inequality split between/within clusters and provinces
  gpi_by_group.csv          gender parity index for clusters and groups
  gpi_by_district.csv       gender parity index for districts
  district_typology.csv     districts in four literacy x gender-gap quadrants

Every rate is calculated from counts. The "Others, Foreigners & Not Stated"
row is left out everywhere, and groups under 10,000 are left out of rankings.
"""
import sqlite3

import numpy as np
import pandas as pd

from common import OUTPUTS, PROCESSED, SMALL_GROUP_THRESHOLD

POWERBI = OUTPUTS / "powerbi"
LEFTOVER = "Others, Foreigners & Not Stated"
UNIVERSE = "Population aged 5+"
SEXES = ["Total", "Male", "Female"]
MIN_CELL = 30          # a cluster's district rate is used only if it has 30+ people there
COUNTS = ["pop_5plus", "literate"]


def rate(literate, pop):
    return 100 * literate / pop


def order_sexes(df: pd.DataFrame, keys: list) -> pd.DataFrame:
    df = df.copy()
    df["sex"] = pd.Categorical(df["sex"], categories=SEXES, ordered=True)
    df = df.sort_values(keys + ["sex"]).reset_index(drop=True)
    df["sex"] = df["sex"].astype(str)
    return df


# ---------- 1. Place-standardised literacy ----------
def cluster_standardised(group_district, groups, district, national) -> pd.DataFrame:
    """Expected cluster literacy if the cluster lived in Nepal's district population mix.

    standardised rate = sum over districts of (national district weight x cluster's
    district rate), using districts where the cluster has MIN_CELL+ people and
    re-weighting over them. coverage_pct says how much of Nepal's district mix
    those districts cover.
    """
    cells = group_district.groupby(["cluster", "district_code", "sex"], as_index=False)[COUNTS].sum()
    weights = district[["district_code", "sex", "pop_5plus"]].rename(columns={"pop_5plus": "nepal_pop"})
    weights["weight"] = weights["nepal_pop"] / weights.groupby("sex")["nepal_pop"].transform("sum")
    cells = cells.merge(weights[["district_code", "sex", "weight"]], on=["district_code", "sex"],
                        validate="many_to_one")
    used = cells[cells["pop_5plus"] >= MIN_CELL].copy()
    used["cell_rate"] = rate(used["literate"], used["pop_5plus"])
    used["weighted"] = used["weight"] * used["cell_rate"]
    std = used.groupby(["cluster", "sex"]).agg(weight_used=("weight", "sum"),
                                               weighted=("weighted", "sum"),
                                               districts_used=("district_code", "nunique"))
    std["standardised_rate"] = std["weighted"] / std["weight_used"]
    std["coverage_pct"] = 100 * std["weight_used"]

    observed = groups.groupby(["cluster", "sex"])[COUNTS].sum()
    observed["observed_rate"] = rate(observed["literate"], observed["pop_5plus"])
    out = observed.join(std[["standardised_rate", "districts_used", "coverage_pct"]]).reset_index()

    nepal = national.set_index("sex")["literacy_rate"]
    out["national_rate"] = out["sex"].map(nepal)
    out["observed_minus_standardised"] = out["observed_rate"] - out["standardised_rate"]
    out["gap_from_national"] = out["observed_rate"] - out["national_rate"]
    out["standardised_gap_from_national"] = out["standardised_rate"] - out["national_rate"]
    out["universe"] = UNIVERSE
    out = out[["cluster", "sex", "pop_5plus", "literate", "observed_rate", "standardised_rate",
               "observed_minus_standardised", "national_rate", "gap_from_national",
               "standardised_gap_from_national", "districts_used", "coverage_pct", "universe"]]
    return order_sexes(out, ["cluster"])


# ---------- 2. Theil decomposition ----------
def theil_terms(literate: pd.Series, pop: pd.Series) -> float:
    """Theil T of literacy across cells: sum of s * ln(s / p), with s = share of
    literate people and p = share of population. Cells with no literate people add 0."""
    s = literate / literate.sum()
    p = pop / pop.sum()
    keep = s > 0
    return float((s[keep] * np.log(s[keep] / p[keep])).sum())


def theil_decomposition(group_district) -> pd.DataFrame:
    """Split literacy inequality across group x district cells into between- and
    within-parts, once by cluster and once by province, for each sex."""
    rows = []
    for sex in SEXES:
        cells = group_district[(group_district["sex"] == sex) & (group_district["pop_5plus"] > 0)]
        cells = cells.sort_values(["district_code", "caste_group"])
        total = theil_terms(cells["literate"], cells["pop_5plus"])
        for dimension in ["cluster", "province"]:
            parts = cells.groupby(dimension)[COUNTS].sum()
            between = theil_terms(parts["literate"], parts["pop_5plus"])
            within = 0.0
            for _, part in cells.groupby(dimension):
                within += part["literate"].sum() / cells["literate"].sum() * \
                    theil_terms(part["literate"], part["pop_5plus"])
            for component, value in [("between", between), ("within", within), ("total", total)]:
                rows.append({"sex": sex, "dimension": dimension, "component": component,
                             "theil_t": value, "share_pct": 100 * value / total,
                             "cells": len(cells), "universe": UNIVERSE})
    return pd.DataFrame(rows)


# ---------- 3. Gender parity index ----------
def parity(df: pd.DataFrame, keys: list) -> pd.DataFrame:
    """One row per key: female/male counts and rates, total rate, gap and GPI."""
    wide = df.pivot_table(index=keys, columns="sex", values=COUNTS, aggfunc="sum")
    out = pd.DataFrame(index=wide.index)
    for sex in ["Female", "Male"]:
        out[f"{sex.lower()}_pop_5plus"] = wide[("pop_5plus", sex)]
        out[f"{sex.lower()}_literate"] = wide[("literate", sex)]
        out[f"{sex.lower()}_rate"] = rate(wide[("literate", sex)], wide[("pop_5plus", sex)])
    out["pop_5plus"] = wide[("pop_5plus", "Total")]
    out["total_rate"] = rate(wide[("literate", "Total")], wide[("pop_5plus", "Total")])
    out["gender_gap_points"] = out["male_rate"] - out["female_rate"]
    out["gpi"] = out["female_rate"] / out["male_rate"]
    return out.reset_index()


def gpi_by_group(groups, dim_group) -> pd.DataFrame:
    clusters = parity(groups, ["cluster"])
    clusters.insert(0, "level", "cluster")
    clusters.insert(1, "name", clusters["cluster"])
    clusters["small_group"] = clusters["pop_5plus"] < SMALL_GROUP_THRESHOLD   # False for all 11
    members = parity(groups, ["caste_group", "cluster"]).rename(columns={"caste_group": "name"})
    members.insert(0, "level", "group")
    members = members.merge(dim_group[["caste_group", "group_key"]],
                            left_on="name", right_on="caste_group", how="left").drop(columns="caste_group")
    members["small_group"] = members["pop_5plus"] < SMALL_GROUP_THRESHOLD
    ranked = ~members["small_group"]
    members.loc[ranked, "rank_gpi_low_first"] = members.loc[ranked, "gpi"].rank(method="min")
    out = pd.concat([clusters, members], ignore_index=True)
    out["group_key"] = out["group_key"].astype("Int64")
    out["rank_gpi_low_first"] = out["rank_gpi_low_first"].astype("Int64")
    out["universe"] = UNIVERSE
    out = out.sort_values(["level", "name"]).reset_index(drop=True)
    return out[["level", "name", "cluster", "group_key", "female_pop_5plus", "female_literate",
                "female_rate", "male_pop_5plus", "male_literate", "male_rate", "pop_5plus",
                "total_rate", "gender_gap_points", "gpi", "small_group", "rank_gpi_low_first",
                "universe"]]


def gpi_by_district(district) -> pd.DataFrame:
    geo = ["district_code", "district", "province", "ecological_belt", "belt_group",
           "is_kathmandu_valley"]
    out = parity(district, geo)
    out["rank_gpi_low_first"] = out["gpi"].rank(method="min").astype(int)
    out["universe"] = UNIVERSE
    out = out.rename(columns={"district_code": "geography_key"}).sort_values("geography_key")
    return out.reset_index(drop=True)


# ---------- 4. District typology ----------
QUADRANTS = {
    (True, False): (1, "Above-average literacy, narrower gender gap"),
    (True, True): (2, "Above-average literacy, wider gender gap"),
    (False, False): (3, "Below-average literacy, narrower gender gap"),
    (False, True): (4, "Below-average literacy, wider gender gap"),
}


def district_typology(gpi_district, national) -> pd.DataFrame:
    nepal = national.set_index("sex")["literacy_rate"]
    national_gap = nepal["Male"] - nepal["Female"]
    out = gpi_district[["geography_key", "district", "province", "ecological_belt", "belt_group",
                        "is_kathmandu_valley", "pop_5plus", "total_rate", "female_rate",
                        "male_rate", "gender_gap_points", "gpi"]].copy()
    out["region"] = out["province"] + " - " + out["belt_group"]
    out["national_rate"] = nepal["Total"]
    out["national_gap_points"] = national_gap
    above = out["total_rate"] > nepal["Total"]
    wider = out["gender_gap_points"] > national_gap
    out["literacy_vs_national"] = np.where(above, "above", "below")
    out["gap_vs_national"] = np.where(wider, "wider", "narrower")
    out["quadrant"] = [QUADRANTS[(a, w)][0] for a, w in zip(above, wider)]
    out["quadrant_label"] = [QUADRANTS[(a, w)][1] for a, w in zip(above, wider)]
    out["universe"] = UNIVERSE
    return out


# ---------- Checks ----------
def check(tables: dict, groups, district, national) -> None:
    std = tables["cluster_standardised"]
    assert std["standardised_rate"].between(0, 100).all(), "standardised rate outside 0-100"
    assert std["coverage_pct"].between(0, 100 + 1e-9).all(), "coverage outside 0-100"
    assert len(std) == groups["cluster"].nunique() * 3, "expected every cluster x 3 sexes"
    for name in ["cluster_standardised", "gpi_by_group"]:
        col = "cluster" if name == "cluster_standardised" else "name"
        assert LEFTOVER not in set(tables[name][col]), f"{name} includes the leftover row"

    theil = tables["theil_decomposition"].pivot_table(index=["sex", "dimension"], columns="component",
                                                      values="theil_t")
    assert np.allclose(theil["between"] + theil["within"], theil["total"], rtol=0, atol=1e-12), \
        "Theil between + within does not equal the total"
    assert theil["total"].groupby("sex").nunique().eq(1).all(), "cluster and province totals differ"

    for name in ["gpi_by_group", "gpi_by_district"]:
        df = tables[name]
        female = rate(df["female_literate"], df["female_pop_5plus"])
        male = rate(df["male_literate"], df["male_pop_5plus"])
        assert np.allclose(df["gpi"], female / male, rtol=0, atol=1e-12), f"{name}: GPI wrong"
        assert np.allclose(df["gender_gap_points"], male - female, rtol=0, atol=1e-12), f"{name}: gap wrong"
    ranked = tables["gpi_by_group"].query("level == 'group'")
    assert ranked.loc[ranked["small_group"], "rank_gpi_low_first"].isna().all(), "small group ranked"

    typology = tables["district_typology"]
    assert len(typology) == 77 and typology["quadrant"].between(1, 4).all(), "typology incomplete"
    assert typology["pop_5plus"].sum() == national.set_index("sex").loc["Total", "pop_5plus"], \
        "districts do not add up to Nepal"


def main():
    group_district = pd.read_csv(PROCESSED / "literacy_group_district.csv")
    group_district = group_district[group_district["caste_group"] != LEFTOVER]
    groups = pd.read_csv(PROCESSED / "literacy_group.csv")
    groups = groups[groups["caste_group"] != LEFTOVER]
    district = pd.read_csv(PROCESSED / "literacy_district.csv")
    national = pd.read_csv(PROCESSED / "literacy_national.csv")
    dim_group = pd.read_csv(POWERBI / "dim_group.csv")

    tables = {
        "cluster_standardised": cluster_standardised(group_district, groups, district, national),
        "theil_decomposition": theil_decomposition(group_district),
        "gpi_by_group": gpi_by_group(groups, dim_group),
        "gpi_by_district": gpi_by_district(district),
    }
    tables["district_typology"] = district_typology(tables["gpi_by_district"], national)
    check(tables, groups, district, national)
    print("Part 2b checks passed.")

    with sqlite3.connect(PROCESSED / "literacy.db") as conn:
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="replace", index=False)
    for name, df in tables.items():
        df.to_csv(POWERBI / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"Saved outputs/powerbi/{name}.csv: {len(df)} rows")
    print("Added the 5 tables to data/processed/literacy.db")


if __name__ == "__main__":
    main()