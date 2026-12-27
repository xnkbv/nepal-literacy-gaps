# Checks on the NSO report's tables (Part 2, step 1)

Source: NSO, *Education and Inclusion in Nepal* (Thematic Report-XVII, Census 2021, 2025). Page numbers are
PDF pages (printed page = PDF page - 31). Everything below was read from the PDF; the evidence tables are
`data/processed/nso_age_column_audit.csv`, `inferred_group_evidence.csv` and `adolescent_text_quotes.csv`.

## 1. Table 5.2: the "Child" and "Adolescent" columns

**Finding:** the "Adolescent (10-19)" column of Table 5.2 is a copy of the "Child (<18)" column. It cannot be used.
The "Child (<18)" column is probably the true child data (probably, not provably).

| Where | Adult 18+ (M/F) | Adolescent 10-19 (M/F) | Child <18 (M/F) | PDF page |
| ----- | --------------- | ---------------------- | --------------- | -------- |
| Table A2.2 / A2.3 / A2.4 national totals | 79.0 / 60.7 | **96.3 / 95.5** | 94.3 / 93.9 | 119 / 121 / 124 |
| Figure 5.1, 2021 bars | 79.0 / 60.7 | **96.3 / 95.5** | 94.3 / 93.9 | 91 |
| Tables 5.3 and 5.4 Total rows | 79.0 / 60.7 | **96.3 / 95.5** | 94.3 / 93.9 | 95 |
| Tables 5.1 and 5.2 Total rows | 79.0 / 60.7 | **94.3 / 93.9** (wrong) | 94.3 / 93.9 | 92, 93 |

- In Table 5.2 the two columns are identical in all 27 category-sex cells, and the Total row of the Adolescent
  column equals the child rate, not the adolescent rate. Four other places print the adolescent national rate as 96.3 / 95.5.
- In Table 5.1 (provinces) the two columns differ row by row, so only that table's Total row is affected.
- The report's text (PDF p.93) quotes adolescent rates above the table's: "exceeds 99 percent" for Hill castes, "surpassed 98 percent"
  for Hill Dalits, about 83 (men) and 78 (women) for Madhesh Dalits. Those are consistent with true adolescent
  rates being 1 to 3 points above the child values in the table (as in Table 5.3). They are approximate and are kept in
  `adolescent_text_quotes.csv`, used nowhere.
- Why the Child column is probably right: its Total matches A2.4 and Figure 5.1; and the child share of each category's 5+ population that
  the printed rates imply (overall = w x child + (1-w) x adult) is 0.17 to 0.40 (median 0.29), higher for Madhesh and religious groups. Category-level
  child values cannot be checked against a second table.
- Also inconsistent in the report: the adult "Both sexes" total is 69.4 in Tables 5.1, 5.2 and A2.3 but 69.1 in Tables 5.3 and 5.4, and the adolescent
  "Both" total is 95.9 in A2.2 but 95.5 in Tables 5.3/5.4. Male and female are used separately here for that reason.

**Treatment:** the generational check compares **Adult (18+)** with **Child (<18, in practice ages 5-17)**. These do not overlap and together make up the
5+ population. **Adolescent (10-19) results by caste are not available and are not reported.** If the child values were also wrong, the generational
results would need to be treated as provisional; they are labelled "probably, not provably, correct" in the chart and in `generational_gap.csv` (`qa_flag`).

## 2. NSO's definition of "secondary"

PDF p.37 (printed p.6): "Secondary education in Nepal covers grades 9 to 12". NSO splits it into secondary (grades 9-10) and higher secondary
(grades 11-12). Basic education is grades 1-8 (primary 1-5, lower secondary 6-8; PDF p.36).
Table A4.2's columns match: Basic (1-8), Secondary (9-12), Bachelor and higher. NSO does not define the A4.2 "Others" column; PDF p.44 only says the 2021
census widened the classification to include informal education and literacy classes, so "Others" is not interpreted here.

**Important for the ladder:** per PDF p.70, the census records the current grade for people still at school and the highest grade completed for everyone
else, and NSO itself restricts most attainment analysis to ages 15+ for that reason. A child in grade 9 therefore counts as "Secondary" in A4.2. The ladder says
"level reached", not "completed". Also note: the report says (p.37) about 38 percent of people aged 5+ have some secondary education; Table A4.2's secondary plus
bachelor-and-higher shares are 37.4% (men) and 30.6% (women), so a both-sexes figure near 38 does not follow from A4.2. This is not reconciled.

## 3. The 14 groups placed differently from their Phase 1 cluster

See `inferred_group_evidence.csv`. **No literacy rate was used to place any group**: placement used census Table 102 population counts only
(national totals exactly, 77 district totals as closely as possible). Literacy rates were used afterwards, as an independent check.
Each group is tested against its Phase 1 default only (all other groups unchanged); a full proof that no other arrangement fits equally well was not completed.

## 4. Attainment by caste for adults only: does NSO publish it?

**Not as numbers by level.**
- Table A4.2 (PDF p.191) covers everyone aged 5+.
- Table A4.4 and Table 4.1 are adults (18+) but by local level, not by caste.
- Figures 4.3 and 4.4 (PDF p.73-74) give average **years** of schooling for ages **15+** by five-year birth cohort and caste, as line charts with no data table;
  the text quotes only two numbers (Madhesh women 0.15 to 5.72 years; "other/foreigner" men just above six years).
- Figure 4.9 and Figure 5.6 are equity indices by birth cohort, also charts.

So an adults-only ladder by caste (secondary, higher) cannot be built from this report without reading values off charts, which was not done.
