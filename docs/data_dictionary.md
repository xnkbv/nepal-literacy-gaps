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
| quadrant_label | 1 Above-average literacy, narrower gender gap · 2 Above-average literacy, wider gender gap · 3 Below-average literacy, narrower gender gap · 4 Below-average literacy, wider gender gap | text | Derived |
| universe | "Population aged 5+" | text | — |

### Other new file

- **nepal_districts.topojson** — 77 district shapes (property `district`) for the quadrant map, made by `04_map.py` from GEO; names match `dim_geography` and `district_typology`.

### Part 2b caveats

- **Standardisation needs a minimum cell size.** District rates from very few people are unstable, so a cluster's district is used only with 30+ people aged 5+. Clusters concentrated in a few areas cover less of Nepal's mix (Madhesi Dalit 80%, Others 72% for both sexes). With no minimum, Madhesi Dalit's standardised rate would be 66.3 instead of 64.3; with a 100-person minimum, 62.1.
- **Theil uses group × district cells,** so it inherits NSO's district-level suppression (caveat 2 above); the excluded leftover row means the cells cover the population aged 5+ minus "Others, Foreigners & Not Stated".

---

## outputs/powerbi/ — Part 2b analysis tables

Made by `analysis/06_analysis.py`, also saved in `literacy.db` (25 tables in total). All figures are for the **population aged 5+**; every table has a `universe` column saying so.

Rules for all five tables:

- Every rate is calculated from added-up counts, never by averaging rates.
- The "Others, Foreigners & Not Stated" row is excluded. The **Others** cluster here therefore holds only Marwadi, Bangali, Done and Punjabi/Sikh, so its rates differ from `cluster_literacy.csv`, which includes the leftover row.
- Groups under 10,000 people aged 5+ are shown but not ranked.

### cluster_standardised.csv — 33 rows (11 clusters × sex)

Place-standardised literacy: the literacy each cluster would have if it lived in Nepal's district population mix. For each district where the cluster has at least 30 people aged 5+, the cluster's district rate is weighted by that district's share of Nepal's population aged 5+ (same sex, from T17); weights are re-scaled over those districts. `coverage_pct` shows how much of Nepal's district mix those districts cover.

| Column                         | Meaning                                                                                                                                         | Unit    | Source                 |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------- | ---------------------- |
| cluster                        | Cluster                                                                                                                                         | text    | CL                     |
| sex                            | Total, Male, Female                                                                                                                             | text    | T34                    |
| pop_5plus                      | Cluster's population aged 5+ (Nepal)                                                                                                            | persons | T34                    |
| literate                       | People who can read and write                                                                                                                   | persons | T34                    |
| observed_rate                  | Cluster's actual literacy rate                                                                                                                  | %       | Derived from T34       |
| standardised_rate              | Expected rate with Nepal's district population mix                                                                                              | %       | Derived from T34 + T17 |
| observed_minus_standardised    | Observed − standardised: the part of the cluster's rate due to where it lives (negative = lives in lower-literacy districts than Nepal overall) | points  | Derived                |
| national_rate                  | Nepal's rate for the same sex                                                                                                                   | %       | Derived from T17       |
| gap_from_national              | Observed − national                                                                                                                             | points  | Derived                |
| standardised_gap_from_national | Standardised − national: the gap that remains once place is held at Nepal's mix                                                                 | points  | Derived                |
| districts_used                 | Districts with 30+ people of the cluster                                                                                                        | count   | Derived                |
| coverage_pct                   | Share of Nepal's district population mix covered by those districts                                                                             | %       | Derived                |
| universe                       | "Population aged 5+"                                                                                                                            | text    | —                      |

`gap_from_national` = `observed_minus_standardised` + `standardised_gap_from_national`, so the two parts show how much of a cluster's gap is place and how much remains within the same places.

### theil_decomposition.csv — 18 rows (3 sexes × 2 dimensions × 3 components)

Theil T index of literacy inequality across all group × district cells (people aged 5+), computed as the sum over cells of s × ln(s / p), where s is the cell's share of literate people and p its share of the population. It is split two ways on the same cells: between/within clusters, and between/within provinces. In each split, between + within = total (checked).

| Column    | Meaning                                                   | Unit                      | Source           |
| --------- | --------------------------------------------------------- | ------------------------- | ---------------- |
| sex       | Total, Male, Female                                       | text                      | T34              |
| dimension | `cluster` or `province`: what the cells are grouped by    | text                      | —                |
| component | `between`, `within` or `total`                            | text                      | —                |
| theil_t   | Theil T value of this component                           | index (0 = no inequality) | Derived from T34 |
| share_pct | Component as % of the total                               | %                         | Derived          |
| cells     | Number of group × district cells used (cells with people) | count                     | Derived          |
| universe  | "Population aged 5+"                                      | text                      | —                |

### gpi_by_group.csv — 153 rows (11 clusters + 142 groups)

Gender parity index (GPI) = female literacy rate ÷ male literacy rate, alongside the point gap. Nepal level.

| Column             | Meaning                                                                                             | Unit    | Source   |
| ------------------ | --------------------------------------------------------------------------------------------------- | ------- | -------- |
| level              | `cluster` or `group`                                                                                | text    | —        |
| name               | Cluster or group name                                                                               | text    | T34 / CL |
| cluster            | Cluster (for a cluster row, itself)                                                                 | text    | CL       |
| group_key          | Group key → dim_group (empty for clusters)                                                          | key     | Derived  |
| female_pop_5plus   | Female population aged 5+                                                                           | persons | T34      |
| female_literate    | Literate females                                                                                    | persons | T34      |
| female_rate        | Female literacy rate                                                                                | %       | Derived  |
| male_pop_5plus     | Male population aged 5+                                                                             | persons | T34      |
| male_literate      | Literate males                                                                                      | persons | T34      |
| male_rate          | Male literacy rate                                                                                  | %       | Derived  |
| pop_5plus          | Population aged 5+, both sexes                                                                      | persons | T34      |
| total_rate         | Literacy rate, both sexes                                                                           | %       | Derived  |
| gender_gap_points  | Male − female rate                                                                                  | points  | Derived  |
| gpi                | Female rate ÷ male rate (1 = parity)                                                                | ratio   | Derived  |
| small_group        | TRUE if fewer than 10,000 people aged 5+ (FALSE for all clusters)                                   | boolean | Derived  |
| rank_gpi_low_first | Rank by GPI among the 89 groups of 10,000+ (1 = lowest parity); empty for clusters and small groups | rank    | Derived  |
| universe           | "Population aged 5+"                                                                                | text    | —        |

### gpi_by_district.csv — 77 rows

| Column              | Meaning                                            | Unit    | Source  |
| ------------------- | -------------------------------------------------- | ------- | ------- |
| geography_key       | District code → dim_geography                      | key     | T17     |
| district            | District name                                      | text    | DL      |
| province            | Province name                                      | text    | DL      |
| ecological_belt     | Mountain, Hill or Terai                            | text    | DL      |
| belt_group          | Belt, with Kathmandu Valley separate               | text    | Derived |
| is_kathmandu_valley | Kathmandu Valley district                          | boolean | DL      |
| female_pop_5plus    | Female population aged 5+                          | persons | T17     |
| female_literate     | Literate females                                   | persons | T17     |
| female_rate         | Female literacy rate                               | %       | Derived |
| male_pop_5plus      | Male population aged 5+                            | persons | T17     |
| male_literate       | Literate males                                     | persons | T17     |
| male_rate           | Male literacy rate                                 | %       | Derived |
| pop_5plus           | Population aged 5+, both sexes                     | persons | T17     |
| total_rate          | Literacy rate, both sexes                          | %       | Derived |
| gender_gap_points   | Male − female rate                                 | points  | Derived |
| gpi                 | Female rate ÷ male rate (1 = parity)               | ratio   | Derived |
| rank_gpi_low_first  | Rank by GPI among 77 districts (1 = lowest parity) | rank    | Derived |
| universe            | "Population aged 5+"                               | text    | —       |

### district_typology.csv — 77 rows

Each district placed in one of four quadrants by comparing its literacy rate with Nepal's rate (76.25%) and its gender gap with Nepal's gap (14.18 points).

| Column               | Meaning                                                                                                                                                                                 | Unit    | Source           |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- | ---------------- |
| geography_key        | District code → dim_geography                                                                                                                                                           | key     | T17              |
| district             | District name (matches `nepal_districts.topojson`)                                                                                                                                      | text    | DL               |
| province             | Province name                                                                                                                                                                           | text    | DL               |
| ecological_belt      | Mountain, Hill or Terai                                                                                                                                                                 | text    | DL               |
| belt_group           | Belt, with Kathmandu Valley separate                                                                                                                                                    | text    | Derived          |
| is_kathmandu_valley  | Kathmandu Valley district                                                                                                                                                               | boolean | DL               |
| pop_5plus            | Population aged 5+                                                                                                                                                                      | persons | T17              |
| total_rate           | Literacy rate, both sexes                                                                                                                                                               | %       | Derived          |
| female_rate          | Female literacy rate                                                                                                                                                                    | %       | Derived          |
| male_rate            | Male literacy rate                                                                                                                                                                      | %       | Derived          |
| gender_gap_points    | Male − female rate                                                                                                                                                                      | points  | Derived          |
| gpi                  | Female rate ÷ male rate                                                                                                                                                                 | ratio   | Derived          |
| region               | `province - belt_group` → dim_region                                                                                                                                                    | text    | Derived          |
| national_rate        | Nepal's total literacy rate                                                                                                                                                             | %       | Derived from T17 |
| national_gap_points  | Nepal's male − female gap                                                                                                                                                               | points  | Derived from T17 |
| literacy_vs_national | `above` if total_rate > national_rate, else `below`                                                                                                                                     | text    | Derived          |
| gap_vs_national      | `wider` if gender_gap_points > national_gap_points, else `narrower`                                                                                                                     | text    | Derived          |
| quadrant             | 1–4 (see quadrant_label)                                                                                                                                                                | code    | Derived          |
| quadrant_label       | 1 Above-average literacy, narrower gender gap · 2 Above-average literacy, wider gender gap · 3 Below-average literacy, narrower gender gap · 4 Below-average literacy, wider gender gap | text    | Derived          |
| universe             | "Population aged 5+"                                                                                                                                                                    | text    | —                |

### Other new file

- **nepal_districts.topojson** — 77 district shapes (property `district`) for the quadrant map, made by `04_map.py` from GEO; names match `dim_geography` and `district_typology`.

### Part 2b caveats

- **Standardisation needs a minimum cell size.** District rates from very few people are unstable, so a cluster's district is used only with 30+ people aged 5+. Clusters concentrated in a few areas cover less of Nepal's mix (Madhesi Dalit 80%, Others 72% for both sexes). With no minimum, Madhesi Dalit's standardised rate would be 66.3 instead of 64.3; with a 100-person minimum, 62.1.
- **Theil uses group × district cells,** so it inherits NSO's district-level suppression (caveat 2 above); the excluded leftover row means the cells cover the population aged 5+ minus "Others, Foreigners & Not Stated".
