# Part 2: Economic outcomes (in progress)

Step 1: an education ladder and a generational check by caste/ethnic category and sex, from NSO's
*Education and Inclusion in Nepal* (Thematic Report-XVII, Census 2021, 2025). Part 1 is read, never changed.

## Run

```powershell
cd "Part 2 - Economic Outcomes"
..\.venv\Scripts\python.exe analysis\run_all.py
```

Needs the NSO PDF in `data/raw/nso_education_inclusion/` (see [docs/sources.md](docs/sources.md)).

| Script | Does | Main outputs (`data/processed/`) |
| ------ | ---- | -------------------------------- |
| `01_extract_nso_tables.py` | Reads Tables 5.2, A3.2, A4.2 from the PDF, with page and table number on every value | `nso_t5_2_literacy_by_age.csv`, `nso_a3_2_school_attendance.csv`, `nso_a4_2_attainment.csv`, `nso_extraction_checks.txt` |
| `02_crosswalk.py` | Maps Part 1's 142 groups / 11 clusters to NSO's 8 categories and tests the mapping | `caste_crosswalk.csv`, `cluster_category_split.csv`, `crosswalk_test_counts.csv`, `crosswalk_test_rates.csv` |
| `03_ladder_and_gap.py` | Builds the ladder and the generational gap | `education_ladder.csv`, `generational_gap.csv`, `generational_gap_change.csv`, `missing_or_excluded_values.csv` |
| `04_powerbi_and_charts.py` | Power BI star schema and two Plotly charts | `outputs/powerbi/*`, `outputs/charts/*` |

## The crosswalk

The report names 8 broad caste categories (section 1.4.1) but does not say which census groups belong to
each. They are found by making Part 1's group counts add up to NSO's census Table 102 (national exact,
77 districts as close as possible). Result: 129 of the 143 census rows (142 groups plus "Others, Foreigners & Not Stated") sit in their Phase 1 cluster's default category.
**14 groups differ and are inferred from counts, not read from an NSO list** (flagged in `caste_crosswalk.csv`).
Test: with the crosswalk, Phase 1 literacy rates aged 5+ match the report's Table 5.2 within 0.05 points in all
24 category-sex cells; with cluster defaults alone the largest difference is 7.8 points.

## Reading the numbers

- **Base population.** Literacy (Table 5.2, "Overall") and attainment (Table A4.2) are both for everyone aged 5+,
  including children still in school. Secondary and degree shares are therefore not adult completion rates.
- **Age bands** (Table 5.2): Adult 18+, Adolescent 10-19, Overall 5+. They overlap and are different people in one
  census, not the same people over time. Each gap is within one band and one sex. The "Child (<18)" column
  repeats the Adolescent column in every row, so it is excluded.
- **Highest category.** `gap_from_highest_pp` is measured from the highest of the 7 named categories in the same
  band and sex (Hill castes every time). "Others, foreigners & not stated" and "Total" are never the benchmark.
- **Derived values.** "Secondary or higher" = Secondary + Bachelor and higher (two printed shares added; up to ±0.1).
- **Not available:** Table A3.2 has no Religious/linguistic or Others rows; there is no caste-by-age series finer
  than 18+ / 10-19. Both are listed in `missing_or_excluded_values.csv`, not estimated.
- Describes associations only; nothing here shows what causes the gaps.

## Power BI (`outputs/powerbi/`)

Rates are published figures and cannot be added up: use "Don't summarize", not Sum.

| Table | Key columns |
| ----- | ----------- |
| `dim_nso_category` | `category_key`, `category`, `short_label`, `colour`, `is_named_category`, `phase1_clusters`, `n_groups`, `pop_5plus` |
| `dim_sex` | `sex_key` 1 Male, 2 Female, 3 Both (keys 1-2 match Part 1) |
| `dim_age_band` | `age_band_key`, `age_band`, `age_definition` |
| `dim_ladder_step` | `step_key`, `short_label`, `denominator` |
| `fact_literacy_by_age` | `category_key`, `age_band_key`, `sex_key`, `literacy_rate_pct`, `gap_from_highest_pp`, `female_minus_male_pp`, `qa_flag` |
| `fact_education_ladder` | `category_key`, `sex_key`, `step_key`, `percent`, `gap_from_highest_pp`, `derived` |
| `fact_generational_change` | `category_key`, `sex_key`, adult and adolescent rates and gaps, `change_in_gap_pp` |
| `bridge_group_category` | `caste_group` (joins Part 1 `dim_group[caste_group]`), `nso_category`, `category_key`, `match_type`, `flag` |

Relationships are one-to-many, single direction, from each `dim_*` to the matching key in the facts.
The Power BI report itself is built separately.
