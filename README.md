# Who Gets to Grow? Education, Caste and Economic Inequality in Nepal

Data pipeline for literacy by district, caste/ethnic group and sex, from the
National Population and Housing Census 2021 (NSO). Python (pandas) extracts,
cleans and validates the census tables; Power BI is used for the visuals.

## Data

All figures come from NSO's Census 2021 results portal
(censusresults.nsonepal.gov.np), saved unchanged in `data/raw/`:

| File                                            | Census table    | Contents                                                                              |
| ----------------------------------------------- | --------------- | ------------------------------------------------------------------------------------- |
| `Indv17_PopulationByLiteracyStatus.csv`         | Table 17        | Population 5+ by literacy status, sex and age; Nepal, province, district, local level |
| `Indv76_LiteracyStatusByCaste.xlsx`             | Caste Table 34  | Literacy status by caste/ethnic group and sex, with published rates                   |
| `Literacy_Status_Cast_Ethnicity_NPHC_2021.xlsx` | Caste Table 102 | Literacy status by NSO's 8 broad caste groups (cross-check only)                      |

**Literacy definition:** literate = "can read and write", divided by all people
aged 5+ (including "read only" and "not stated"). This is NSO's own definition,
and every recalculated rate matches NSO's published rate.

## Project structure

```
data/raw/            census files as downloaded (never modified)
data/processed/      lookups, extracted tables, clean tables, literacy.db
analysis/            pipeline scripts
outputs/powerbi/     star schema CSVs for Power BI
```

## How to run

Requires Python 3.11+. From the project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analysis\run_all.py
```

The full run takes about 20 seconds. Each stage can also be run on its own:

| Script                     | Stage     | Output                                                                                                           |
| -------------------------- | --------- | ---------------------------------------------------------------------------------------------------------------- |
| `analysis/01_extract.py`   | Extract   | Inspection report per raw file (`data/processed/inspection/`) and flat-header CSVs (`data/processed/extracted/`) |
| `analysis/02_transform.py` | Transform | Tidy tables `data/processed/literacy_*.csv`                                                                      |
| `analysis/03_load.py`      | Load      | `data/processed/literacy.db` and `outputs/powerbi/*.csv`                                                         |
| `analysis/run_all.py`      | All       | Runs the three stages in order and stops at the first failure                                                    |
| `analysis/common.py`       | —         | Shared folders, settings and file-reading helpers                                                                |

## Lookups (editable)

Both files are in `data/processed/`. Edit them, then rerun `run_all.py`.

- **`district_lookup.csv`**: district → province (7) → ecological belt
  (Mountain / Hill / Terai) → Kathmandu Valley flag. Joined on the census
  district code. Belts are not in the census literacy files; rows with a
  `belt_note` are borderline cases worth checking.
- **`caste_cluster_lookup.csv`**: all 142 groups plus "Others, Foreigners &
  Not Stated" → one of 11 clusters. Joined on the exact census name.
  `needs_review` marks less certain assignments.

## Clean tables

Each table has one row per unit × sex (Total, Male, Female) with `pop_5plus`,
`literate`, `literacy_rate`, `gender_gap_points` (male − female rate),
`female_male_ratio` (female ÷ male rate) and `gap_from_national` (rate −
Nepal's rate for the same sex).

| Table                    | Unit                                                                             | Rows |
| ------------------------ | -------------------------------------------------------------------------------- | ---- |
| `literacy_national`      | Nepal                                                                            | 3    |
| `literacy_district`      | District                                                                         | 231  |
| `literacy_province`      | Province                                                                         | 21   |
| `literacy_province_belt` | Province × belt, Kathmandu Valley separate within Bagmati                        | 54   |
| `literacy_cluster`       | Caste cluster                                                                    | 33   |
| `literacy_group`         | Caste/ethnic group, with NSO's published rate, `rate_mismatch` and `small_group` | 429  |

All aggregates are built by adding up counts, never by averaging rates.
`small_group` = fewer than 10,000 people aged 5+.

## Validation

`02_transform.py` and `03_load.py` stop with an error if any check fails:

- Districts, provinces, province × belt, clusters and groups each add up exactly to Nepal's total, for both sexes
- The caste file and the district file agree on Nepal's total
- Provinces added up from districts equal NSO's published province rows
- Every rate is between 0 and 100
- No district or caste group is missing from the lookups, and every cluster name is one of the 11
- Male + Female = Total for every district and group
- Every Power BI fact row links to a dimension row, and no dimension key is duplicated

Recalculated rates are compared with NSO's published rates. Any difference
over 0.5 points is flagged in `rate_mismatch`; the current data has none.

## Power BI

Load the five CSVs from `outputs/powerbi/`.

**Relationships** (all one-to-many, single direction):

- `dim_geography[geography_key]` → `fact_literacy_geography[geography_key]`
- `dim_group[group_key]` → `fact_literacy_group[group_key]`
- `dim_sex[sex_key]` → `fact_literacy_geography[sex_key]` and `fact_literacy_group[sex_key]`

There are two fact tables because the census gives district figures and caste
figures separately, never district × caste. The facts hold counts only; rates
are DAX measures, so every total is calculated from counts.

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

Source note for every visual: "Source: National Population and Housing Census 2021, NSO".

## Adding more data later

For example, Census 2011/2001 caste tables or NLSS poverty by group:

1. Save the file unchanged in `data/raw/`. `01_extract.py` will inspect it and
   flatten its headers automatically.
2. Read its inspection report, then add a function in `02_transform.py` that
   maps its columns to the same tidy shape (unit, sex, `pop_5plus`, `literate`)
   and joins the existing lookups.
3. Add any new caste names to `caste_cluster_lookup.csv`. The unmapped-group
   check will list the missing ones.
