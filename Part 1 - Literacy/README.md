# Who Gets to Grow? Education, Caste and Economic Inequality in Nepal

Literacy in Nepal by place, caste/ethnicity and sex, from the National Population
and Housing Census 2021 (NSO). This repository is the data side of the project:
a Python (pandas) pipeline that extracts the census tables, cleans and validates
them, and loads them into SQLite and a Power BI model. The dashboard itself is
built in Power BI.

**Goal:** show who is left behind in literacy (by province, ecological belt,
caste/ethnic cluster and group, and between women and men), with every figure
traceable to an NSO table and every rate calculated from counts.

## Data

All figures come from NSO's Census 2021 results portal
(censusresults.nsonepal.gov.np), saved unchanged in `data/raw/`:

| File                                            | Census table | Contents                                                                                                    |
| ----------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------- |
| `Indv17_PopulationByLiteracyStatus.csv`         | Table 17     | Population 5+ by literacy status, sex and age; Nepal, province, district, local level                       |
| `Indv76_LiteracyStatusByCaste.xlsx`             | Table 34     | Literacy status by caste/ethnic group and sex, with published rates; Nepal, province, district, local level |
| `Literacy_Status_Cast_Ethnicity_NPHC_2021.xlsx` | Table 102    | Literacy status by NSO's 8 broad caste groups (reference only)                                              |
| `geo/nepal-districts-new.geojson`               | —            | District boundaries, geoJSON-Nepal (MIT licence), for the maps                                              |

**Literacy definition:** literate = "can read and write", divided by all people
aged 5+ (including "read only" and "not stated"). This is NSO's own definition,
and every recalculated rate matches NSO's published rate.

Every column of every output is described in
[docs/data_dictionary.md](docs/data_dictionary.md).

## Project structure

```
data/raw/                 census files and district boundaries, as downloaded (never modified)
data/processed/           lookups, extracted tables, clean tables, literacy.db
data/processed/extracted/ raw tables with flat headers (made by 01_extract.py)
data/processed/inspection/ layout report per raw file
analysis/                 pipeline scripts
outputs/powerbi/          Power BI tables, map shapes, colour palette and the .pbix report
outputs/charts/           Plotly versions of two Part 2 charts (HTML + PNG)
docs/                     data dictionary and cluster method
```

## How to run

Requires Python 3.11+ (and Google Chrome, only for the PNG charts). From the
project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analysis\run_all.py
```

`run_all.py` runs the four stages in order and stops at the first failure.
The full run takes about 30 seconds.

| Script                     | Stage                             | Output                                                                       |
| -------------------------- | --------------------------------- | ---------------------------------------------------------------------------- |
| `analysis/01_extract.py`   | Extract                           | Layout report per raw file and flat-header CSVs                              |
| `analysis/02_transform.py` | Transform                         | Clean tables `data/processed/literacy_*.csv` and `small_group_shortfall.csv` |
| `analysis/03_load.py`      | Load                              | `data/processed/literacy.db` and the Power BI tables in `outputs/powerbi/`   |
| `analysis/04_map.py`       | Map                               | `nepal_provinces.topojson` and `nepal_regions.topojson` for Power BI         |
| `analysis/05_charts.py`    | Charts (optional, run separately) | Two Plotly charts in `outputs/charts/` and `cluster_colours.json`            |
| `analysis/common.py`       | —                                 | Shared folders, settings and file-reading helpers                            |

## Part 1: geography

Literacy by sex for Nepal, 7 provinces, 77 districts and 18 regions
(province × ecological belt, with Kathmandu Valley separate inside Bagmati).

- Clean tables: `literacy_national`, `literacy_province`, `literacy_province_belt`, `literacy_district`
- Power BI star schema: `fact_literacy_geography` + `dim_geography` + `dim_sex`, holding counts only, with rates as DAX measures
- Maps: province and region shapes whose names match `dim_geography`
- Lookup: `district_lookup.csv` (district → province → ecological belt → Kathmandu Valley)

## Part 2: caste/ethnicity

Literacy by sex for 142 caste/ethnic groups, grouped into 11 clusters, nationally
and by province and district.

- Clusters: `caste_cluster_lookup.csv`, built and reviewed as described in
  [docs/cluster_method.md](docs/cluster_method.md) (National Dalit Commission
  list for Dalit groups, majority-belt rule for inner Terai groups)
- Clean tables: `literacy_group`, `literacy_cluster`, `literacy_group_province`,
  `literacy_group_district`, `literacy_cluster_province_belt`, `small_group_shortfall`
- Power BI: `fact_literacy_group` + `dim_group`, plus ready-made display tables
  (`cluster_literacy`, `group_literacy`, `cluster_spread`, `same_place_comparison`,
  `group_location`, `small_groups_appendix`, `dim_region`, `national_reference`)

**Caveats:** groups under 10,000 people aged 5+ (53 of 142) are flagged
`small_group` and left out of rankings. Below national level, NSO folds very
small caste counts into "Others, Foreigners & Not Stated", so small groups add
up slightly short at province and district level; this is logged per group in
`small_group_shortfall.csv`. Details are in the data dictionary.

## Validation

The pipeline stops with an error if any of these fail:

- Districts, provinces, province × belt, clusters and groups each add up exactly to Nepal's total, for every sex
- The caste table (T34) and the district table (T17) agree on Nepal's total
- Provinces added up from districts equal NSO's published province rows
- In every province and district, the caste groups add up exactly to that area's "All caste" total, and that total equals T17's figure for the area
- Every rate is between 0 and 100
- No district or caste group is missing from the lookups, and every cluster name is one of the 11
- Male + Female = Total for every district and group
- Every Power BI fact and display row links to a dimension row, and no dimension key is duplicated
- The map shapes match all 77 districts and all 18 regions in `dim_geography`

Recalculated rates are compared with NSO's published rates; any difference over
0.5 points is flagged in `rate_mismatch`. The current data has none.

## Power BI

Load the CSVs from `outputs/powerbi/`. Relationships are all one-to-many,
single direction:

| From (1)                       | To (many)                                                                          |
| ------------------------------ | ---------------------------------------------------------------------------------- |
| `dim_geography[geography_key]` | `fact_literacy_geography[geography_key]`                                           |
| `dim_group[group_key]`         | `fact_literacy_group`, `group_literacy`, `group_location`, `small_groups_appendix` |
| `dim_sex[sex_key]`             | `fact_literacy_geography`, `fact_literacy_group`                                   |
| `cluster_literacy[cluster]`    | `dim_group`, `cluster_spread`, `same_place_comparison`                             |
| `dim_region[region]`           | `dim_geography`, `same_place_comparison`, `group_location`                         |

There are two fact tables because the census gives district figures and caste
figures separately, never district × caste.

**Measures** (geography shown; for caste groups, use the same pattern with
`fact_literacy_group` and `dim_group`):

```DAX
Literacy Rate = DIVIDE(SUM(fact_literacy_geography[literate]), SUM(fact_literacy_geography[pop_5plus])) * 100
Male Rate = CALCULATE([Literacy Rate], dim_sex[sex] = "Male")
Female Rate = CALCULATE([Literacy Rate], dim_sex[sex] = "Female")
Gender Gap (points) = [Male Rate] - [Female Rate]
Female to Male Ratio = DIVIDE([Female Rate], [Male Rate])
National Rate = CALCULATE([Literacy Rate], REMOVEFILTERS(dim_geography))
Gap from National = [Literacy Rate] - [National Rate]
```

Source note for every visual: "Source: National Population and Housing Census 2021, NSO. Population aged 5+."

## Adding more data later

For example, Census 2011/2001 caste tables or NLSS poverty by group:

1. Save the file unchanged in `data/raw/`. `01_extract.py` will inspect it and
   flatten its headers automatically.
2. Read its inspection report, then add a function in `02_transform.py` that
   maps its columns to the same tidy shape (unit, sex, `pop_5plus`, `literate`)
   and joins the existing lookups.
3. Add any new caste names to `caste_cluster_lookup.csv`. The unmapped-group
   check will list the missing ones.
