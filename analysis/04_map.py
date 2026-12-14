"""Stage 4 - Map shapes for Power BI.

Merges the 77 district boundaries into:
  outputs/powerbi/nepal_provinces.topojson  7 provinces   (match on: province)
  outputs/powerbi/nepal_regions.topojson    18 regions    (match on: region)
  outputs/powerbi/nepal_districts.topojson  77 districts  (match on: district)

A region is a province x belt ("Bagmati - Hill"), with Kathmandu Valley as its
own region inside Bagmati. Names come from dim_geography.csv, so the shapes
match the Power BI data exactly. Run 03_load.py first.

Boundaries: data/raw/geo/nepal-districts-new.geojson
(github.com/mesaugat/geoJSON-Nepal, MIT licence)
"""
import geopandas as gpd
import pandas as pd
import topojson as tp

from common import OUTPUTS, PROCESSED, RAW

BOUNDARIES = RAW / "geo" / "nepal-districts-new.geojson"
POWERBI = OUTPUTS / "powerbi"

# The boundary file spells three districts differently from district_lookup.csv
GEO_NAME_FIX = {
    "Chitawan": "Chitwan",
    "Kabhrepalanchok": "Kavrepalanchok",
    "Makawanpur": "Makwanpur",
}

SIMPLIFY = 0.002   # degrees (~200 m); keeps the files small enough for Power BI


def load_districts() -> gpd.GeoDataFrame:
    """District shapes joined to dim_geography (province, belt, region)."""
    shapes = gpd.read_file(BOUNDARIES)[["DIST_EN", "geometry"]]
    shapes["district"] = shapes["DIST_EN"].replace(GEO_NAME_FIX)
    shapes["geometry"] = shapes.geometry.make_valid()

    dim = pd.read_csv(POWERBI / "dim_geography.csv")
    lookup = pd.read_csv(PROCESSED / "district_lookup.csv")[["district_code", "district"]]
    dim = dim.merge(lookup, left_on="geography_key", right_on="district_code",
                    suffixes=("", "_lookup"))

    districts = shapes.merge(dim, on="district", how="outer", indicator=True)
    unmatched = districts.loc[districts["_merge"] != "both", "district"].tolist()
    assert not unmatched, f"districts not matched between map and data: {unmatched}"
    assert len(districts) == 77, f"expected 77 districts, got {len(districts)}"
    return gpd.GeoDataFrame(districts.drop(columns="_merge"), geometry="geometry", crs=shapes.crs)


def save_topojson(gdf: gpd.GeoDataFrame, key: str, name: str) -> None:
    shapes = gdf.dissolve(by=key, as_index=False)[[key, "geometry"]]
    topo = tp.Topology(shapes, prequantize=True, toposimplify=SIMPLIFY, object_name=name)
    path = POWERBI / f"{name}.topojson"
    topo.to_json(path)
    print(f"Saved outputs/powerbi/{path.name}: {len(shapes)} shapes, "
          f"{path.stat().st_size / 1024:.0f} KB")


def main():
    districts = load_districts()

    assert districts["province"].nunique() == 7, "expected 7 provinces"
    dim_regions = set(pd.read_csv(POWERBI / "dim_geography.csv")["region"])
    assert set(districts["region"]) == dim_regions, "map regions differ from dim_geography"

    save_topojson(districts, "province", "nepal_provinces")
    save_topojson(districts, "region", "nepal_regions")
    save_topojson(districts, "district", "nepal_districts")
    print("Regions:", ", ".join(sorted(dim_regions)))


if __name__ == "__main__":
    main()