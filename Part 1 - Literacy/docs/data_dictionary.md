# Data dictionary

Every CSV the pipeline produces, column by column. All figures come from the
National Population and Housing Census 2021 (NPHC 2021), National Statistics
Office (NSO), and cover the **population aged 5 and over**.

## Sources

| Code        | Source                                                                                                                                       | File in `data/raw/`                             |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| **T17**     | NPHC 2021 Table 17: Population aged 5 years and above by literacy status (Nepal, province, district, local level × sex × age)                | `Indv17_PopulationByLiteracyStatus.csv`         |
| **T34**     | NPHC 2021 Table 34: Literacy status by caste and sex (Nepal, province, district, local level × 142 groups × sex, with NSO's published rates) | `Indv76_LiteracyStatusByCaste.xlsx`             |
| **T102**    | NPHC 2021 Table 102: Literacy status by caste/ethnicity groups (NSO's 8 broad groups). Extracted for reference only; not used in any output  | `Literacy_Status_Cast_Ethnicity_NPHC_2021.xlsx` |
| **DL**      | Project lookup: district → province, ecological belt, Kathmandu Valley                                                                       | `data/processed/district_lookup.csv`            |
| **CL**      | Project lookup: caste group → cluster (see [cluster_method.md](cluster_method.md))                                                           | `data/processed/caste_cluster_lookup.csv`       |
| **GEO**     | District boundaries, geoJSON-Nepal (github.com/mesaugat/geoJSON-Nepal, MIT licence)                                                          | `geo/nepal-districts-new.geojson`               |
| **Derived** | Calculated by this pipeline from the counts above                                                                                            | —                                               |

## Definitions used throughout

- **Literate** = the census answer "can read and write". People who can read only, or did not state their literacy, are counted in the population but not as literate. This is NSO's own definition; every rate the pipeline recalculates matches NSO's published rate in T34 exactly.
- **Literacy rate** = 100 × literate ÷ population aged 5+, in **percent (0–100)**. Every rate for a province, belt, cluster or other aggregate is calculated from **added-up counts**, never by averaging rates.
- **Gender gap** = male rate − female rate, in **percentage points**.
- **Female-to-male ratio** = female rate ÷ male rate (unitless; 1 = parity).
- **Gap from national** = rate − Nepal's rate for the **same sex**, in percentage points.
- **sex** takes the values `Total`, `Male` and `Female`. The census literacy tables report only male and female, and Male + Female = Total for every area and group (checked).
- **belt_group** = the ecological belt (Mountain, Hill, Terai), except that Kathmandu, Lalitpur and Bhaktapur are their own group, `Kathmandu Valley`, inside Bagmati.
- **region** = `province - belt_group`, e.g. `Bagmati - Kathmandu Valley` (18 regions).
- **Small group** = a caste/ethnic group with fewer than **10,000** people aged 5+ nationally (53 of 142 groups).

## Caveats

1. **Small groups.** Rates for groups under 10,000 people are shown but left out of rankings; for groups under 1,000 a few people can move the rate by several points (`small_groups_appendix.csv` carries a note per group).
2. **NSO suppression below national level.** In T34, NSO folds very small caste counts within a province or district into "Others, Foreigners & Not Stated". Area totals stay exact, but a small group's province or district rows add up to less than its national figure (531 people in total at province level, 8,143 at district level). 31 groups fall short by more than 1% and are flagged in `small_group_shortfall.csv`; none of them has 10,000+ people. The "Others, Foreigners & Not Stated" row absorbs these counts, so it is a leftover category, not a real group, and is excluded from group tables and rankings.
3. **Age.** All counts are people aged 5+, not total population.
4. **Sex.** No category beyond male and female is published in these tables.
5. **Clusters and belts are project classifications.** The 11 clusters follow [cluster_method.md](cluster_method.md); ecological belts follow the official NSO classification for the districts checked there.

---

## data/processed/ — lookups

### district_lookup.csv — 77 rows, one per district (editable)

| Column               | Meaning                                                                           | Unit    | Source |
| -------------------- | --------------------------------------------------------------------------------- | ------- | ------ |
| district_code        | Census district code, 1–77 (join key)                                             | code    | T17    |
| district             | Standardised district name (e.g. Chitwan, Nawalparasi East)                       | text    | DL     |
| district_census_name | District name exactly as in the census                                            | text    | T17    |
| province_code        | Census province code, 1–7                                                         | code    | T17    |
| province             | Province name (Koshi, Madhesh, Bagmati, Gandaki, Lumbini, Karnali, Sudurpashchim) | text    | DL     |
| ecological_belt      | Mountain, Hill or Terai                                                           | text    | DL     |
| is_kathmandu_valley  | TRUE for Kathmandu, Lalitpur, Bhaktapur                                           | boolean | DL     |
| belt_note            | Note on how the belt was confirmed (blank if none)                                | text    | DL     |

### caste_cluster_lookup.csv — 143 rows, one per caste group (editable)

| Column       | Meaning                                                                             | Unit   | Source |
| ------------ | ----------------------------------------------------------------------------------- | ------ | ------ |
| caste_group  | Group name exactly as in T34 (join key); includes "Others, Foreigners & Not Stated" | text   | T34    |
| cluster      | One of the 11 clusters                                                              | text   | CL     |
| needs_review | `no` for every group after the 2026-12-14 review                                    | yes/no | CL     |
| review_note  | Reason for the assignment (e.g. "kept: NDC list", "data rule: 64.9% Terai")         | text   | CL     |

## data/processed/ — Part 1: geography

### literacy_national.csv — 3 rows (Nepal × sex)

| Column            | Meaning                             | Unit    | Source  |
| ----------------- | ----------------------------------- | ------- | ------- |
| sex               | Total, Male, Female                 | text    | T17     |
| pop_5plus         | Population aged 5+                  | persons | T17     |
| literate          | People who can read and write       | persons | T17     |
| literacy_rate     | Literacy rate                       | %       | Derived |
| gap_from_national | Always 0 (this is the national row) | points  | Derived |

### literacy_district.csv — 231 rows (77 districts × sex)

| Column               | Meaning                                                       | Unit    | Source  |
| -------------------- | ------------------------------------------------------------- | ------- | ------- |
| district_code        | Census district code                                          | code    | T17     |
| sex                  | Total, Male, Female                                           | text    | T17     |
| pop_5plus            | Population aged 5+                                            | persons | T17     |
| literate             | People who can read and write                                 | persons | T17     |
| district             | Standardised district name                                    | text    | DL      |
| district_census_name | District name as in the census                                | text    | DL      |
| province_code        | Province code                                                 | code    | DL      |
| province             | Province name                                                 | text    | DL      |
| ecological_belt      | Mountain, Hill or Terai                                       | text    | DL      |
| is_kathmandu_valley  | Kathmandu Valley district                                     | boolean | DL      |
| belt_note            | Belt note from the lookup                                     | text    | DL      |
| literacy_rate        | Literacy rate                                                 | %       | Derived |
| belt_group           | Belt, with Kathmandu Valley separate                          | text    | Derived |
| gender_gap_points    | Male − female rate for this district (same on all 3 sex rows) | points  | Derived |
| female_male_ratio    | Female ÷ male rate (same on all 3 sex rows)                   | ratio   | Derived |
| gap_from_national    | Rate − Nepal's rate for the same sex                          | points  | Derived |

### literacy_province.csv — 21 rows (7 provinces × sex)

Added up from the district counts; checked equal to T17's own province rows.

| Column            | Meaning                              | Unit    | Source  |
| ----------------- | ------------------------------------ | ------- | ------- |
| province_code     | Province code                        | code    | T17     |
| province          | Province name                        | text    | DL      |
| sex               | Total, Male, Female                  | text    | T17     |
| pop_5plus         | Population aged 5+                   | persons | T17     |
| literate          | People who can read and write        | persons | T17     |
| literacy_rate     | Literacy rate                        | %       | Derived |
| gender_gap_points | Male − female rate                   | points  | Derived |
| female_male_ratio | Female ÷ male rate                   | ratio   | Derived |
| gap_from_national | Rate − Nepal's rate for the same sex | points  | Derived |

### literacy_province_belt.csv — 54 rows (18 regions × sex)

Same columns as `literacy_province.csv`, plus **belt_group** (text, Derived). Regions that do not exist (e.g. Lumbini Mountain) have no rows.

## data/processed/ — Part 2: caste/ethnicity

### literacy_group.csv — 429 rows (143 groups × sex, Nepal level)

| Column            | Meaning                                              | Unit    | Source  |
| ----------------- | ---------------------------------------------------- | ------- | ------- |
| caste_group       | Group name as in T34                                 | text    | T34     |
| sex               | Total, Male, Female                                  | text    | T34     |
| pop_5plus         | Population aged 5+                                   | persons | T34     |
| literate          | People who can read and write                        | persons | T34     |
| published_rate    | NSO's published literacy rate                        | %       | T34     |
| literacy_rate     | Rate recalculated from counts                        | %       | Derived |
| rate_difference   | Absolute difference, recalculated vs published       | points  | Derived |
| rate_mismatch     | TRUE if the difference is over 0.5 points (none are) | boolean | Derived |
| cluster           | Cluster                                              | text    | CL      |
| needs_review      | Review status from the lookup                        | yes/no  | CL      |
| review_note       | Reason for the cluster assignment                    | text    | CL      |
| gender_gap_points | Male − female rate (same on all 3 sex rows)          | points  | Derived |
| female_male_ratio | Female ÷ male rate (same on all 3 sex rows)          | ratio   | Derived |
| gap_from_national | Rate − Nepal's rate for the same sex                 | points  | Derived |
| small_group       | TRUE if fewer than 10,000 people aged 5+             | boolean | Derived |

### literacy_cluster.csv — 33 rows (11 clusters × sex)

Added up from the group counts in `literacy_group.csv`.

| Column            | Meaning                              | Unit    | Source  |
| ----------------- | ------------------------------------ | ------- | ------- |
| cluster           | Cluster                              | text    | CL      |
| sex               | Total, Male, Female                  | text    | T34     |
| pop_5plus         | Population aged 5+                   | persons | T34     |
| literate          | People who can read and write        | persons | T34     |
| literacy_rate     | Literacy rate                        | %       | Derived |
| gender_gap_points | Male − female rate                   | points  | Derived |
| female_male_ratio | Female ÷ male rate                   | ratio   | Derived |
| gap_from_national | Rate − Nepal's rate for the same sex | points  | Derived |

### literacy_group_province.csv — 2,325 rows (group × province × sex)

Groups with nobody in a province have no row there.

| Column             | Meaning                                                               | Unit    | Source  |
| ------------------ | --------------------------------------------------------------------- | ------- | ------- |
| province_code      | Province code                                                         | code    | T34     |
| province           | Province name                                                         | text    | DL      |
| caste_group        | Group name                                                            | text    | T34     |
| cluster            | Cluster                                                               | text    | CL      |
| sex                | Total, Male, Female                                                   | text    | T34     |
| pop_5plus          | Population aged 5+ in this province                                   | persons | T34     |
| literate           | People who can read and write                                         | persons | T34     |
| literacy_rate      | Literacy rate (empty if pop_5plus is 0 for this sex)                  | %       | Derived |
| share_of_group_pop | This province's share of the group's national 5+ population, same sex | %       | Derived |

### literacy_group_district.csv — 12,921 rows (group × district × sex)

| Column              | Meaning                                                               | Unit    | Source  |
| ------------------- | --------------------------------------------------------------------- | ------- | ------- |
| district_code       | Census district code                                                  | code    | T34     |
| district            | Standardised district name                                            | text    | DL      |
| province_code       | Province code                                                         | code    | DL      |
| province            | Province name                                                         | text    | DL      |
| ecological_belt     | Mountain, Hill or Terai                                               | text    | DL      |
| belt_group          | Belt, with Kathmandu Valley separate                                  | text    | Derived |
| is_kathmandu_valley | Kathmandu Valley district                                             | boolean | DL      |
| caste_group         | Group name                                                            | text    | T34     |
| cluster             | Cluster                                                               | text    | CL      |
| sex                 | Total, Male, Female                                                   | text    | T34     |
| pop_5plus           | Population aged 5+ in this district                                   | persons | T34     |
| literate            | People who can read and write                                         | persons | T34     |
| literacy_rate       | Literacy rate (empty if pop_5plus is 0 for this sex)                  | %       | Derived |
| share_of_group_pop  | This district's share of the group's national 5+ population, same sex | %       | Derived |

### literacy_cluster_province_belt.csv — 588 rows (cluster × region × sex)

Added up from `literacy_group_district.csv`. Because of NSO suppression (caveat 2), the "Others" cluster includes counts folded in from small groups.

| Column            | Meaning                              | Unit    | Source  |
| ----------------- | ------------------------------------ | ------- | ------- |
| cluster           | Cluster                              | text    | CL      |
| province_code     | Province code                        | code    | DL      |
| province          | Province name                        | text    | DL      |
| belt_group        | Belt, with Kathmandu Valley separate | text    | Derived |
| sex               | Total, Male, Female                  | text    | T34     |
| pop_5plus         | Population aged 5+                   | persons | T34     |
| literate          | People who can read and write        | persons | T34     |
| literacy_rate     | Literacy rate                        | %       | Derived |
| gender_gap_points | Male − female rate                   | points  | Derived |
| female_male_ratio | Female ÷ male rate                   | ratio   | Derived |
| gap_from_national | Rate − Nepal's rate for the same sex | points  | Derived |

### small_group_shortfall.csv — 143 rows (one per group, both sexes)

| Column                 | Meaning                                                     | Unit    | Source  |
| ---------------------- | ----------------------------------------------------------- | ------- | ------- |
| caste_group            | Group name                                                  | text    | T34     |
| cluster                | Cluster                                                     | text    | CL      |
| national_pop_5plus     | Group's national population aged 5+                         | persons | T34     |
| province_sum           | Sum of the group's province rows                            | persons | T34     |
| province_shortfall     | national − province sum (negative = receives folded counts) | persons | Derived |
| province_shortfall_pct | Shortfall as % of national                                  | %       | Derived |
| district_sum           | Sum of the group's district rows                            | persons | T34     |
| district_shortfall     | national − district sum                                     | persons | Derived |
| district_shortfall_pct | Shortfall as % of national                                  | %       | Derived |
| flag_over_1pct         | TRUE if either shortfall is over 1%                         | boolean | Derived |

## data/processed/ — intermediate files

- **extracted/** — one CSV per raw file, with title rows removed and multi-row headers flattened into single names (e.g. `Male | Read & WRite`). Values are exactly as in the raw file; column names follow the raw headers (T17: `prov, dist, gapa, sex, agegrp, provname, dname, gapaname, sexname, agegrpname, rowtotal, a_readwrite, b_readonly, c_noreadwrite, d_notstd`; T34: codes, `Area`, `Caste Name`, and Total / Read & Write / Read Only / No Read & Write / Not Stated for Both Sexes, Male and Female, plus NSO's three literacy rates; T102: four `Area` levels, `Caste/Ethnicity`, the four literacy-status counts and `Literacy Rate`).
- **inspection/** — a text report per raw file describing its layout (made by `01_extract.py`).
- **literacy.db** — SQLite database with the 12 tables above (all `literacy_*` tables, both lookups and the shortfall log) plus the 8 Part 2 display tables below, under the same names.

---

## outputs/powerbi/ — Part 1 star schema

Facts hold **counts only** (Male and Female rows; Total = Male + Female). Rates are DAX measures, `DIVIDE(SUM(literate), SUM(pop_5plus))`, so every aggregate comes from counts.

### fact_literacy_geography.csv — 154 rows (district × sex)

| Column        | Meaning                        | Unit    | Source  |
| ------------- | ------------------------------ | ------- | ------- |
| geography_key | District key → dim_geography   | key     | T17     |
| sex_key       | 1 = Male, 2 = Female → dim_sex | key     | Derived |
| pop_5plus     | Population aged 5+             | persons | T17     |
| literate      | People who can read and write  | persons | T17     |

### fact_literacy_group.csv — 286 rows (group × sex, Nepal level)

| Column    | Meaning                        | Unit    | Source  |
| --------- | ------------------------------ | ------- | ------- |
| group_key | Group key → dim_group          | key     | Derived |
| sex_key   | 1 = Male, 2 = Female → dim_sex | key     | Derived |
| pop_5plus | Population aged 5+             | persons | T34     |
| literate  | People who can read and write  | persons | T34     |

### dim_geography.csv — 77 rows

| Column              | Meaning                                                | Unit    | Source  |
| ------------------- | ------------------------------------------------------ | ------- | ------- |
| geography_key       | District code (key)                                    | key     | T17     |
| district            | Standardised district name                             | text    | DL      |
| province_code       | Province code                                          | code    | DL      |
| province            | Province name                                          | text    | DL      |
| ecological_belt     | Mountain, Hill or Terai                                | text    | DL      |
| belt_group          | Belt, with Kathmandu Valley separate                   | text    | Derived |
| is_kathmandu_valley | Kathmandu Valley district                              | boolean | DL      |
| region              | `province - belt_group`; matches the region map shapes | text    | Derived |

### dim_group.csv — 143 rows

| Column      | Meaning                                  | Unit    | Source  |
| ----------- | ---------------------------------------- | ------- | ------- |
| group_key   | Group key, 1–143 (alphabetical)          | key     | Derived |
| caste_group | Group name                               | text    | T34     |
| cluster     | Cluster                                  | text    | CL      |
| small_group | TRUE if fewer than 10,000 people aged 5+ | boolean | Derived |

### dim_sex.csv — 2 rows

| Column  | Meaning        | Unit | Source  |
| ------- | -------------- | ---- | ------- |
| sex_key | 1 or 2         | key  | Derived |
| sex     | Male or Female | text | Derived |

## outputs/powerbi/ — Part 2 display tables

Ready-made results, one row per item, with rates already calculated from counts.

### cluster_literacy.csv — 11 rows (also the cluster dimension)

| Column            | Meaning                               | Unit    | Source           |
| ----------------- | ------------------------------------- | ------- | ---------------- |
| cluster           | Cluster (key)                         | text    | CL               |
| sort_order        | 1 = lowest total literacy             | rank    | Derived          |
| total_rate        | Literacy rate, both sexes             | %       | Derived from T34 |
| male_rate         | Male literacy rate                    | %       | Derived from T34 |
| female_rate       | Female literacy rate                  | %       | Derived from T34 |
| gender_gap_points | Male − female rate                    | points  | Derived          |
| pop_5plus         | Population aged 5+                    | persons | T34              |
| literate          | People who can read and write         | persons | T34              |
| display_note      | Note for charts (set for Others only) | text    | Derived          |

### group_literacy.csv — 142 rows (all groups except the "Others, Foreigners & Not Stated" leftover row)

| Column                | Meaning                                                                            | Unit    | Source           |
| --------------------- | ---------------------------------------------------------------------------------- | ------- | ---------------- |
| group_key             | Group key → dim_group                                                              | key     | Derived          |
| caste_group           | Group name                                                                         | text    | T34              |
| cluster               | Cluster                                                                            | text    | CL               |
| total_rate            | Literacy rate, both sexes                                                          | %       | Derived from T34 |
| male_rate             | Male literacy rate                                                                 | %       | Derived from T34 |
| female_rate           | Female literacy rate                                                               | %       | Derived from T34 |
| gender_gap_points     | Male − female rate                                                                 | points  | Derived          |
| pop_5plus             | Population aged 5+                                                                 | persons | T34              |
| literate              | People who can read and write                                                      | persons | T34              |
| gap_from_national     | Total rate − Nepal's total rate                                                    | points  | Derived          |
| gap_from_cluster      | Total rate − own cluster's total rate                                              | points  | Derived          |
| small_group           | TRUE if fewer than 10,000 people aged 5+                                           | boolean | Derived          |
| rank_total_low_first  | Rank by total rate among 89 groups of 10,000+ (1 = lowest); empty for small groups | rank    | Derived          |
| rank_female_low_first | Rank by female rate, same rules                                                    | rank    | Derived          |

### cluster_spread.csv — 11 rows (groups of 10,000+ only)

| Column          | Meaning                                    | Unit   | Source  |
| --------------- | ------------------------------------------ | ------ | ------- |
| cluster         | Cluster                                    | text   | CL      |
| groups_10k_plus | Number of groups of 10,000+ in the cluster | count  | Derived |
| min_rate        | Lowest group total rate                    | %      | Derived |
| median_rate     | Median group total rate                    | %      | Derived |
| max_rate        | Highest group total rate                   | %      | Derived |
| range_points    | max − min                                  | points | Derived |
| lowest_group    | Group with the lowest rate                 | text   | Derived |
| highest_group   | Group with the highest rate                | text   | Derived |
| sort_order      | Same order as cluster_literacy             | rank   | Derived |

### same_place_comparison.csv — 33 rows (11 clusters in each of Madhesh, Koshi and Lumbini Terai)

Clusters with 10,000+ people aged 5+ in the area. Built from district rows, so caveat 2 applies (the Others row is unreliable here).

| Column            | Meaning                                       | Unit    | Source           |
| ----------------- | --------------------------------------------- | ------- | ---------------- |
| region            | Region key → dim_region                       | text    | Derived          |
| province          | Province                                      | text    | DL               |
| belt_group        | Belt                                          | text    | Derived          |
| cluster           | Cluster                                       | text    | CL               |
| total_rate        | Cluster's literacy rate in this area          | %       | Derived from T34 |
| male_rate         | Male rate in this area                        | %       | Derived from T34 |
| female_rate       | Female rate in this area                      | %       | Derived from T34 |
| gender_gap_points | Male − female rate                            | points  | Derived          |
| gap_from_area     | Total rate − the area's overall rate          | points  | Derived          |
| pop_5plus         | Cluster's population aged 5+ in the area      | persons | T34              |
| share_of_area_pop | Cluster's share of the area's 5+ population   | %       | Derived          |
| area_total_rate   | The area's overall literacy rate (all groups) | %       | Derived from T17 |

### group_location.csv — 114 rows (10 lowest groups × every region where they live)

| Column               | Meaning                                              | Unit    | Source  |
| -------------------- | ---------------------------------------------------- | ------- | ------- |
| group_key            | Group key → dim_group                                | key     | Derived |
| caste_group          | Group name                                           | text    | T34     |
| cluster              | Cluster                                              | text    | CL      |
| rank_total_low_first | The group's national rank (1 = lowest)               | rank    | Derived |
| region               | Region key → dim_region                              | text    | Derived |
| province             | Province                                             | text    | DL      |
| belt_group           | Belt                                                 | text    | Derived |
| location_rank        | 1 = region with the largest share of this group      | rank    | Derived |
| share_of_group_pop   | Region's share of the group's national 5+ population | %       | Derived |
| pop_5plus            | Group's population aged 5+ in this region            | persons | T34     |
| literacy_rate_here   | Group's literacy rate in this region                 | %       | Derived |

### small_groups_appendix.csv — 53 rows (groups under 10,000)

| Column                 | Meaning                                                    | Unit    | Source           |
| ---------------------- | ---------------------------------------------------------- | ------- | ---------------- |
| group_key              | Group key → dim_group                                      | key     | Derived          |
| caste_group            | Group name                                                 | text    | T34              |
| cluster                | Cluster                                                    | text    | CL               |
| total_rate             | Literacy rate, both sexes                                  | %       | Derived from T34 |
| male_rate              | Male literacy rate                                         | %       | Derived from T34 |
| female_rate            | Female literacy rate                                       | %       | Derived from T34 |
| gender_gap_points      | Male − female rate                                         | points  | Derived          |
| pop_5plus              | Population aged 5+                                         | persons | T34              |
| district_shortfall_pct | Share of the group NSO folds into Others at district level | %       | Derived          |
| reliability_note       | How far to trust the rates                                 | text    | Derived          |

### dim_region.csv — 18 rows

| Column        | Meaning                                                       | Unit | Source  |
| ------------- | ------------------------------------------------------------- | ---- | ------- |
| region_key    | 1–18                                                          | key  | Derived |
| region        | `province - belt_group` (key; links to dim_geography[region]) | text | Derived |
| province_code | Province code                                                 | code | DL      |
| province      | Province name                                                 | text | DL      |
| belt_group    | Belt, with Kathmandu Valley separate                          | text | Derived |

### national_reference.csv — 3 rows

| Column        | Meaning                                       | Unit    | Source  |
| ------------- | --------------------------------------------- | ------- | ------- |
| sex           | Total, Male, Female                           | text    | T17     |
| pop_5plus     | Population aged 5+                            | persons | T17     |
| literate      | People who can read and write                 | persons | T17     |
| literacy_rate | Nepal's literacy rate (76.25 / 83.55 / 69.37) | %       | Derived |

## outputs/powerbi/ — other files

- **cluster_colours.json** — one hex colour per cluster, shared by all Part 2 visuals.
- **nepal_provinces.topojson** (7 shapes, property `province`) and **nepal_regions.topojson** (18 shapes, property `region`) — map shapes for Power BI, dissolved from GEO district boundaries; names match `dim_geography`.
- **map_visual.py** — Power BI Python visual script for the labelled map.
- **nepal_literacy.pbix** — the Power BI report.

---

## outputs/powerbi/ — Part 2b analysis tables

Made by `analysis/06_analysis.py`, also saved in `literacy.db` (25 tables in total). All figures are for the **population aged 5+**; every table has a `universe` column saying so.

Rules for all five tables:

- Every rate is calculated from added-up counts, never by averaging rates.
- The "Others, Foreigners & Not Stated" row is excluded. The **Others** cluster here therefore holds only Marwadi, Bangali, Done and Punjabi/Sikh, so its rates differ from `cluster_literacy.csv`, which includes the leftover row.
- Groups under 10,000 people aged 5+ are shown but not ranked.

### cluster_standardised.csv — 33 rows (11 clusters × sex)

Place-standardised literacy: the literacy each cluster would have if it lived in Nepal's district population mix. For each district where the cluster has at least 30 people aged 5+, the cluster's district rate is weighted by that district's share of Nepal's population aged 5+ (same sex, from T17); weights are re-scaled over those districts. `coverage_pct` shows how much of Nepal's district mix those districts cover.

| Column | Meaning | Unit | Source |
|---|---|---|---|
| cluster | Cluster | text | CL |
| sex | Total, Male, Female | text | T34 |
| pop_5plus | Cluster's population aged 5+ (Nepal) | persons | T34 |
| literate | People who can read and write | persons | T34 |
| observed_rate | Cluster's actual literacy rate | % | Derived from T34 |
| standardised_rate | Expected rate with Nepal's district population mix | % | Derived from T34 + T17 |
| observed_minus_standardised | Observed − standardised: the part of the cluster's rate due to where it lives (negative = lives in lower-literacy districts than Nepal overall) | points | Derived |
| national_rate | Nepal's rate for the same sex | % | Derived from T17 |
| gap_from_national | Observed − national | points | Derived |
| standardised_gap_from_national | Standardised − national: the gap that remains once place is held at Nepal's mix | points | Derived |
| districts_used | Districts with 30+ people of the cluster | count | Derived |
| coverage_pct | Share of Nepal's district population mix covered by those districts | % | Derived |
| universe | "Population aged 5+" | text | — |

`gap_from_national` = `observed_minus_standardised` + `standardised_gap_from_national`, so the two parts show how much of a cluster's gap is place and how much remains within the same places.

### theil_decomposition.csv — 18 rows (3 sexes × 2 dimensions × 3 components)

Theil T index of literacy inequality across all group × district cells (people aged 5+), computed as the sum over cells of s × ln(s / p), where s is the cell's share of literate people and p its share of the population. It is split two ways on the same cells: between/within clusters, and between/within provinces. In each split, between + within = total (checked).

| Column | Meaning | Unit | Source |
|---|---|---|---|
| sex | Total, Male, Female | text | T34 |
| dimension | `cluster` or `province`: what the cells are grouped by | text | — |
| component | `between`, `within` or `total` | text | — |
| theil_t | Theil T value of this component | index (0 = no inequality) | Derived from T34 |
| share_pct | Component as % of the total | % | Derived |
| cells | Number of group × district cells used (cells with people) | count | Derived |
| universe | "Population aged 5+" | text | — |

### gpi_by_group.csv — 153 rows (11 clusters + 142 groups)

Gender parity index (GPI) = female literacy rate ÷ male literacy rate, alongside the point gap. Nepal level.

| Column | Meaning | Unit | Source |
|---|---|---|---|
| level | `cluster` or `group` | text | — |
| name | Cluster or group name | text | T34 / CL |
| cluster | Cluster (for a cluster row, itself) | text | CL |
| group_key | Group key → dim_group (empty for clusters) | key | Derived |
| female_pop_5plus | Female population aged 5+ | persons | T34 |
| female_literate | Literate females | persons | T34 |
| female_rate | Female literacy rate | % | Derived |
| male_pop_5plus | Male population aged 5+ | persons | T34 |
| male_literate | Literate males | persons | T34 |
| male_rate | Male literacy rate | % | Derived |
| pop_5plus | Population aged 5+, both sexes | persons | T34 |
| total_rate | Literacy rate, both sexes | % | Derived |
| gender_gap_points | Male − female rate | points | Derived |
| gpi | Female rate ÷ male rate (1 = parity) | ratio | Derived |
| small_group | TRUE if fewer than 10,000 people aged 5+ (FALSE for all clusters) | boolean | Derived |
| rank_gpi_low_first | Rank by GPI among the 89 groups of 10,000+ (1 = lowest parity); empty for clusters and small groups | rank | Derived |
| universe | "Population aged 5+" | text | — |

### gpi_by_district.csv — 77 rows

| Column | Meaning | Unit | Source |
|---|---|---|---|
| geography_key | District code → dim_geography | key | T17 |
| district | District name | text | DL |
| province | Province name | text | DL |
| ecological_belt | Mountain, Hill or Terai | text | DL |
| belt_group | Belt, with Kathmandu Valley separate | text | Derived |
| is_kathmandu_valley | Kathmandu Valley district | boolean | DL |
| female_pop_5plus | Female population aged 5+ | persons | T17 |
| female_literate | Literate females | persons | T17 |
| female_rate | Female literacy rate | % | Derived |
| male_pop_5plus | Male population aged 5+ | persons | T17 |
| male_literate | Literate males | persons | T17 |
| male_rate | Male literacy rate | % | Derived |
| pop_5plus | Population aged 5+, both sexes | persons | T17 |
| total_rate | Literacy rate, both sexes | % | Derived |
| gender_gap_points | Male − female rate | points | Derived |
| gpi | Female rate ÷ male rate (1 = parity) | ratio | Derived |
| rank_gpi_low_first | Rank by GPI among 77 districts (1 = lowest parity) | rank | Derived |
| universe | "Population aged 5+" | text | — |

### district_typology.csv — 77 rows

Each district placed in one of four quadrants by comparing its literacy rate with Nepal's rate (76.25%) and its gender gap with Nepal's gap (14.18 points).

| Column | Meaning | Unit | Source |
|---|---|---|---|
| geography_key | District code → dim_geography | key | T17 |
| district | District name (matches `nepal_districts.topojson`) | text | DL |
| province | Province name | text | DL |
| ecological_belt | Mountain, Hill or Terai | text | DL |
| belt_group | Belt, with Kathmandu Valley separate | text | Derived |
| is_kathmandu_valley | Kathmandu Valley district | boolean | DL |
| pop_5plus | Population aged 5+ | persons | T17 |
| total_rate | Literacy rate, both sexes | % | Derived |
| female_rate | Female literacy rate | % | Derived |
| male_rate | Male literacy rate | % | Derived |
| gender_gap_points | Male − female rate | points | Derived |
| gpi | Female rate ÷ male rate | ratio | Derived |
| region | `province - belt_group` → dim_region | text | Derived |
| national_rate | Nepal's total literacy rate | % | Derived from T17 |
| national_gap_points | Nepal's male − female gap | points | Derived from T17 |
| literacy_vs_national | `above` if total_rate > national_rate, else `below` | text | Derived |
| gap_vs_national | `wider` if gender_gap_points > national_gap_points, else `narrower` | text | Derived |
| quadrant | 1–4 (see quadrant_label) | code | Derived |
| quadrant_label | 1 Higher literacy, smaller gap · 2 Higher literacy, larger gap · 3 Lower literacy, smaller gap · 4 Lower literacy, larger gap (compared with Nepal's rate and gap) | text | Derived |
| universe | "Population aged 5+" | text | — |

### Other new file

- **nepal_districts.topojson** — 77 district shapes (property `district`) for the quadrant map, made by `04_map.py` from GEO; names match `dim_geography` and `district_typology`.

### Part 2b caveats

- **Standardisation needs a minimum cell size.** District rates from very few people are unstable, so a cluster's district is used only with 30+ people aged 5+. Clusters concentrated in a few areas cover less of Nepal's mix (Madhesi Dalit 80%, Others 72% for both sexes). With no minimum, Madhesi Dalit's standardised rate would be 66.3 instead of 64.3; with a 100-person minimum, 62.1.
- **Theil uses group × district cells,** so it inherits NSO's district-level suppression (caveat 2 above); the excluded leftover row means the cells cover the population aged 5+ minus "Others, Foreigners & Not Stated".

