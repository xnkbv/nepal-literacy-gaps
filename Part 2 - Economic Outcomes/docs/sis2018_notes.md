# Nepal Social Inclusion Survey 2018: extraction notes and checks

Source: Gurung, Pradhan & Shakya, *State of Social Inclusion in Nepal: Caste, Ethnicity and Gender* (Central Department of Anthropology, Tribhuvan University, 2020). Survey year **2018**. Printed page = PDF page - 34.
Scripts: `analysis/05_extract_sis2018.py`, `06_extract_sis2018_sampling_errors.py`, `07_match_and_join_sis2018.py`. Table inventory: `sis2018_table_inventory.csv`.

## What was extracted (all 88 groups each)

| Annex | Measure | Unit / base | PDF (printed) | Split by sex? |
| ----- | ------- | ----------- | ------------- | ------------- |
| 4.2 | Literate | % of persons aged 6+ | 232 (198) | yes |
| 4.4 | Completed grade 8 or above | % of persons aged 18+ | 234 (200) | yes |
| 5.6 | Household has land | % of households | 247 (213) | no (household) |
| 5.7 | Household has a woman who owns land | % of households | 247 (213) | no |
| 5.8 | Household sharecropping | % of households | 248 (214) | no |
| 5.10 | Main occupation: agriculture / non-agriculture / casual labour | % of households | 249 (215) | no |
| 5.11 | Major source of cash income: same three types | % of households | 250 (216) | no |
| 5.12 | Member out-migrated for work | % of households | 251 (217) | no |
| 5.17A | Average annual consumption per person (2018 used) | NPR per person | 255 (221) | no |
| 5.18 | Spends over 2/3 of consumption on food | % of households | 257 (223) | no |
| 5.19 | Food sufficient all year from own production | % of households | 257 (223) | no |
| 5.20 | Poverty Probability Index (2018 used) | % of households | 258 (224) | no |

Skipped on request: 4.1, 4.3, 4.5, 4.6, 5.1, 5.9, 5.13, 5.15, 5.17B, composite indices 9.9A/9.10A.
Land and occupation are household-level yes/no or type shares. The survey publishes no land area, no individual occupation and no income amounts.

## Checks run before using the data

1. **Inflation in 5.17A: unclear, so 2018 only.** The report text (PDF 113-114, printed 80-81) says 2012 and 2018 are "compared ... with adjustments for the inflation rate", and gives a national 2012 nominal figure of NPR 34,641 (NPR 37,369 after inflation adjustment). Annex 5.17A itself does not say which one its 2012 column is. The unweighted mean of the annex's 88 group values for 2012 is 34,681, close to the nominal figure and not to the adjusted one. That suggests, but does not prove, the 2012 column is nominal. Only the 2018 column is used. The 2012 column stays in `sis2018_annex_5_17A.csv`, not in the Power BI facts.
2. **The 10 PPI questions (Annex B, PDF 218, printed 184; scorecard by Schreiner 2013, built on NLSS 2010/11):**
   1. Number of household members
   2. **Job type of the male head or spouse in the past seven days (occupation)**
   3. Number of bedrooms
   4. Main material of outside walls
   5. Main roof material
   6. Whether the home has a kitchen
   7. Type of cooking stove
   8. Type of toilet
   9. Number of telephones
   10. **Whether the household owns, sharecrops in or mortgages in farmland, and whether any is irrigated (land)**

   No question is about education. **Questions 2 and 10 are about occupation and land**, so the PPI is partly built from the things it would be compared with. The PPI rows carry a note in the Power BI fact table; do not use the PPI as an independent outcome when testing links to land or occupation. Annex 5.19 (food from own production) is also tied to land. The 2012 PPI was back-calculated from 2018 information (PDF 114): another reason to use 2018 only.
3. **Aggregate rows kept apart.** 5.17A has 7 starred "All ..." rows (Hill Chhetris, Madhesi B/C, Madhesi OCs, Hill Dalits, Madhesi Dalits, Mt./Hill Janajatis, Tarai Janajatis). 5.18, 5.19 and 5.20 have 5 "Subtotal" rows each. All 22 are in `sis2018_aggregate_rows.csv` and not in any 88-group table. Newar, Muslim and Marwadi carry a star in 5.17A but are single groups, so they stay with the 88. The subtotals close five sorted blocks of 18, 17, 18, 17, 18 groups (sorted by the first column of that table); their meaning is not explained in the report.
4. **88 groups in every table: yes.** No group is missing from any of the 12 tables; group names and codes agree across all 12; the code counts (HB 1, HC 3, MBC 3, MOC 24, HD 5, MD 9, M/HJ 28, TJ 12, plus Newar, Muslim, Marwadi) match Box 3.1.

See `data/processed/sis2018/sis2018_validation_checks.csv` for all checks.

## Validation results

- GPI equals female/male in 4.2 and 4.4 (max difference 0.000); both-sexes values lie between male and female; 5.10 and 5.11 rows sum to 100.
- 5.17A % change recomputes from the printed 2012 and 2018 values. 5.20 % change differs from the recomputed value by up to 0.7 points in 16 rows, all within the rounding range of the one-decimal printed values.
- Annex A (sampling errors) agrees with the annex tables for 71 of 72 comparisons (within 0.30 points; Annex A has 3 decimals, annex tables 1). **One real mismatch: Limbu literacy, Annex 4.2 prints 83.0, Annex A prints 0.839.** Annex 4.2 is used (its male 91.9 and female 74.2 are consistent with 83.0); the Annex A error values for that row are shown as printed with a note.
- One source oddity kept as printed: Byasi's PPI rose from 19.9 (2012) to 31.0 (2018), while almost every other group fell.

## Matching to the census, clusters and NSO categories

87 of 88 survey groups are matched to Census 2021 group names: 80 high confidence (same name or spelling variant), 7 medium, 1 none (Jhangad: no group of that name in the census table Part 1 uses; Oraon/Kudukh is a possible alias, not verified, so nothing is attached).
Medium: Damai/Dholi = Pariyar, Kami = Bishwokarma, Sarki = Mijar (aliases); Sudhi = Sundi (spelling); Badhae/Kamar = Badhaee/Badhee + Kamar and Bhote/Walung = Bhote + Walung (survey merges two census groups; census counts summed); Tharu (census also has Ranatharu, left out because it is unclear whether the survey includes it).
These matches are mine, from names. They are not an official concordance. See `crosswalk_confidence` and `crosswalk_note` in `dim_sis2018_group.csv`.

Where the survey's own grouping and the Part 2 NSO crosswalk differ (all flagged in `grouping_flags`):
- **Danuwar**: survey says Mountain/Hill Janajati; the NSO crosswalk (inferred from NSO counts) puts it in Tarai Janajatis.
- **Darai, Bote, Raji**: survey says Mountain/Hill Janajati and the NSO crosswalk agrees (it moved them from the Phase 1 Tarai Janajati cluster). So the survey independently supports 3 of the 4 groups the crosswalk moved from their cluster in the Janajati direction, and disagrees on Danuwar.
- **Dhanuk**: survey and NSO crosswalk both say Tarai Janajati; Phase 1 cluster is Madhesi other castes.

## Sample size and margin of error

- Design: 200 households in every group (17,600 households; 92,566 people; 34,723 interviews). The number of people actually interviewed per group is **not published**.
- Published sampling errors (standard error, design effect, relative error, 95% interval) exist for **24 groups and 7 variables only** (Annex A, PDF 211-216, printed 177-182). For the other 64 groups no margin of error is published; the report's design assumption is about +/-10 points at 95% (p = 0.5, design effect 2.0). No margin was estimated here.
- "Weighted cases" in Annex A are weighted counts, not raw sample sizes. Flags in `dim_sis2018_group.csv`: `sample_flag`, `published_high_relative_error_vars` (relative error 0.30 or more), `small_survey_group_flag` (weighted household cases under 200).

## Census 2021 literacy as a cross-check

Kept in separate columns and a separate table (`fact_sis2018_vs_census2021_literacy_crosscheck.csv`): census literacy is **2021, population aged 5+**; the survey is **2018, aged 6+**. They are never combined into one rate, and the difference is not a change over time.
Both-sexes ranking of groups agrees closely: rank correlation 0.94 over the 87 matched groups. The survey figure is below the census figure for most groups (median gap about -6 points), and the largest gaps are for small Madhesi and Dalit groups (Badi, Lohar, Tatma, Sonar, Koche, Halkhor; 14-18 points). With 200 households per group and different ages and years, this is a description of how the two sources line up, not an error estimate for either.
