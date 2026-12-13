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
"""
import sqlite3

import pandas as pd

from common import OUTPUTS, PROCESSED

TABLES = ["national", "district", "province", "province_belt", "cluster", "group"]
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


def main():
    tables = {name: pd.read_csv(PROCESSED / f"literacy_{name}.csv") for name in TABLES}
    lookups = {name: pd.read_csv(PROCESSED / f"{name}.csv") for name in LOOKUPS}

    load_sqlite({**{f"literacy_{n}": df for n, df in tables.items()}, **lookups})

    star = build_star(tables["district"], tables["group"])
    check_star(star, tables["national"])

    POWERBI.mkdir(parents=True, exist_ok=True)
    for name, df in star.items():
        df.to_csv(POWERBI / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"Saved outputs/powerbi/{name}.csv: {len(df)} rows")
    print("All load checks passed.")


if __name__ == "__main__":
    main()