# Part 2: Economic outcomes

Step 2 (added): the Nepal Social Inclusion Survey 2018 (88 groups): land, occupation, living standards and education by group, matched to the census crosswalk. See [docs/sis2018_notes.md](docs/sis2018_notes.md).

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
| `01_extract_nso_tables.py` | Reads Tables 5.2, A3.2, A4.2 from the PDF, with page and table number on every value, and audits the age columns | `nso_t5_2_literacy_by_age.csv`, `nso_a3_2_school_attendance.csv`, `nso_a4_2_attainment.csv`, `nso_age_column_audit.csv`, `nso_extraction_checks.txt` |
| `02_crosswalk.py` | Maps Part 1's 142 groups / 11 clusters to NSO's 8 categories and tests the mapping | `caste_crosswalk.csv`, `cluster_category_split.csv`, `crosswalk_test_counts.csv`, `crosswalk_test_rates.csv` |
| `02b_inferred_group_evidence.py` | Evidence for each of the 14 groups placed differently from their cluster | `inferred_group_evidence.csv` |
| `03_ladder_and_gap.py` | Builds the ladder and the generational gap (with illiteracy rates and ratios) | `education_ladder.csv`, `generational_gap.csv`, `generational_gap_change.csv`, `adolescent_text_quotes.csv`, `missing_or_excluded_values.csv` |
| `04_powerbi_and_charts.py` | Power BI star schema and two Plotly charts | `outputs/powerbi/*`, `outputs/charts/*` |
| `05_extract_sis2018.py` | 12 survey annex tables, 88 groups each, with annex table, PDF and printed page on every value; aggregate rows kept apart | `data/processed/sis2018/sis2018_annex_*.csv`, `sis2018_values_long.csv`, `sis2018_aggregate_rows.csv` |
| `06_extract_sis2018_sampling_errors.py` | Published sampling errors (24 groups x 7 variables) | `sis2018_published_sampling_errors.csv` |
| `07_match_and_join_sis2018.py` | Matches groups to census, clusters and NSO categories; sample flags; census cross-check; validation | `data/processed/sis2018_group_analysis_wide.csv`, `sis2018/sis2018_validation_checks.csv`, `outputs/powerbi/dim_sis2018_group.csv`, `fact_sis2018_outcomes_long.csv`, `fact_sis2018_vs_census2021_literacy_crosscheck.csv` |
| `08_education_vs_living_standards.py` | Education vs living standards across the 88 groups (correlations, fits, robustness, outliers, gender gap); results in [docs/sis2018_education_vs_living_standards.md](docs/sis2018_education_vs_living_standards.md) | `outputs/powerbi/fact_sis2018_education_outcome_correlations.csv`, `..._fits.csv`, `..._fit_parameters.csv`, `fact_sis2018_furthest_from_pattern.csv`, `fact_sis2018_grade8_gender_gap.csv` |

## The crosswalk

The report names 8 broad caste categories (section 1.4.1) but does not say which census groups belong to
each. They are found by making Part 1's group counts add up to NSO's census Table 102 (national exact,
77 districts as close as possible). Result: 129 of the 143 census rows (142 groups plus "Others, Foreigners & Not Stated") sit in their Phase 1 cluster's default category.
**14 groups differ and are inferred from counts, not read from an NSO list** (flagged in `caste_crosswalk.csv`; evidence in `inferred_group_evidence.csv`).
**No literacy rate was used to place any group.** Test: with the crosswalk, Phase 1 literacy rates aged 5+ match the report's Table 5.2 within 0.05 points in all
24 category-sex cells; with cluster defaults alone the largest difference is 7.8 points. The district counts favour the assigned category over the default for 13 of the 14 groups
(Nurang, 35 people, cannot be tested); the independent rate check backs the three biggest effects (Dhanuk, Marwadi, Bangali) and is inconclusive for the rest.

## Reading the numbers

- **Age bands: Adult 18+ vs Child <18 (ages 5-17).** They do not overlap and make up the 5+ base. Table 5.2's printed "Adolescent (10-19)" column is a copy of
  its Child column (the national adolescent rate is 96.3 / 95.5, not the 94.3 / 93.9 printed there), so **adolescent results by caste are not available**.
  The Child column is *probably*, not provably, the true child data. Details and page numbers: [docs/nso_report_checks.md](docs/nso_report_checks.md).
- **Different people, one census.** The two bands are generations in one census, not the same people followed over time. "Adults" includes every age above 18.
- **Base population.** Literacy (Table 5.2, "Overall") and attainment (Table A4.2) are both for everyone aged 5+, including children.
  Attainment is the *current grade* for people still at school and the highest grade completed for others, so a child in grade 9 counts as "secondary". Secondary = grades 9-12 (NSO, PDF p.37).
  The ladder is therefore a "level reached" ladder, not an adult completion ladder. NSO does not publish attainment levels by caste for adults only (see the checks note).
- **Gaps and ratios.** `gap_from_highest_pp` is the highest category's rate minus the category's, in the same band and sex (Hill castes every time; "Others, foreigners & not stated"
  and "Total" are never the benchmark). `illiteracy_ratio_to_benchmark` divides the category's illiteracy (100 - literacy) by Hill castes'. In points the gap narrowed for every category among
  children; as a ratio it widened for Madhesh/Tarai castes, Madhesh/Tarai Dalits and religious/linguistic groups, because Hill castes' child illiteracy is only 2.1%. Rates are printed
  to 1 decimal, so `ratio_max_rounding_error_pct` is given for every ratio.
- **Derived values.** "Secondary or higher" = Secondary + Bachelor and higher (two printed shares added; up to 0.1 off).
- **Not available** (listed in `missing_or_excluded_values.csv`, never estimated): Table A3.2 rows for Religious/linguistic and Others; adolescent caste literacy; any caste-by-age series
  finer than 18+ / <18; adult-only attainment by caste. Adult "Both sexes" is 69.4 in some tables and 69.1 in others, so male and female are used separately.
- Describes associations only; nothing here shows what causes the gaps.

## Power BI (`outputs/powerbi/`)

Rates are published figures and cannot be added up: use "Don't summarize", not Sum.

| Table | Key columns |
| ----- | ----------- |
| `dim_nso_category` | `category_key`, `category`, `short_label`, `colour`, `is_named_category`, `phase1_clusters`, `n_groups`, `pop_5plus` |
| `dim_sex` | `sex_key` 1 Male, 2 Female, 3 Both (keys 1-2 match Part 1) |
| `dim_age_band` | `age_band_key`, `age_band` (Adult, Child, Overall), `age_definition` |
| `dim_ladder_step` | `step_key`, `short_label`, `denominator` |
| `fact_literacy_by_age` | `category_key`, `age_band_key`, `sex_key`, `literacy_rate_pct`, `gap_from_highest_pp`, `female_minus_male_pp`, `illiteracy_rate_pct`, `illiteracy_ratio_to_benchmark`, `ratio_max_rounding_error_pct`, `female_to_male_illiteracy_ratio`, `qa_flag` |
| `fact_education_ladder` | `category_key`, `sex_key`, `step_key`, `percent`, `gap_from_highest_pp`, `derived` |
| `fact_generational_change` | `category_key`, `sex_key`, adult and child rates, gaps and illiteracy ratios, `change_in_gap_pp` |
| `bridge_group_category` | `caste_group` (joins Part 1 `dim_group[caste_group]`), `nso_category`, `category_key`, `match_type`, `flag` |

Relationships are one-to-many, single direction, from each `dim_*` to the matching key in the facts.
The Power BI report is [outputs/Part2_charts.pbix](outputs/Part2_charts.pbix).

### Survey tables (2018)

| Table | Key columns |
| ----- | ----------- |
| `dim_sis2018_group` | `group_key` (88 rows), `survey_code`, `census_group_names_matched`, `crosswalk_confidence`, `phase1_cluster`, `nso_category_crosswalk`, `grouping_flags`, `design_households_interviewed`, `published_sampling_error`, `sample_flag`, census 2021 literacy (age 5+) by sex |
| `fact_sis2018_outcomes_long` | `group_key`, `survey_year` 2018, `measure`, `sex` (Male, Female, Both sexes, or Household), `level` (individual or household), `can_split_by_sex`, `value`, `unit`, `base`, `annex_table`, `pdf_page`, `printed_page`, published SE and 95% interval where available, `measurement_note` |
| `fact_sis2018_vs_census2021_literacy_crosscheck` | survey literacy (2018, age 6+) beside census literacy (2021, age 5+), by sex; cross-check only |

Join `dim_sis2018_group[group_key]` to `fact_sis2018_outcomes_long[group_key]` (one to many). Household measures cannot be split by sex.
Note: the main education measures are Annex 4.2 and 4.4 from the same 2018 survey; census literacy is only a cross-check.
