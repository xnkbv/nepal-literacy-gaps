# Education and living standards across the 88 groups (survey 2018 only)

Script: `analysis/08_education_vs_living_standards.py`. Unit: the group (88), each counted once. Everything is from the 2018 survey; the census is not used.
Results describe groups, not individuals, and are associations, not causes. Spearman correlation = how well the ranking of groups on schooling matches their ranking on the outcome (1 = identical order, 0 = none). 95% intervals are bootstrap intervals over groups (5,000 resamples, fixed seed); a second analytic interval agrees to within 0.014. Permutation p-values for the main 88-group correlations are all below 0.0002 (none of 5,000 shuffles matched), so only the sizes and intervals are worth reading.

Outcomes: consumption per person (5.17A, 2018), share of households spending over 2/3 of consumption on food (5.18, called "food share"), Poverty Probability Index (5.20). For consumption a higher value is better off; for food share and PPI a lower value is better off, so their correlations with schooling are expected to be negative.

## 1-3. The main pairs (n = 88 groups)

| Education measure | Consumption | Food share | PPI |
| ----------------- | ----------- | ---------- | --- |
| Grade 8+, adults 18+ (4.4) | **0.76** (0.63 to 0.85) | **-0.60** (-0.73 to -0.43) | **-0.75** (-0.84 to -0.62) |
| Literacy, age 6+ (4.2) | **0.82** (0.73 to 0.89) | **-0.57** (-0.69 to -0.41) | **-0.79** (-0.86 to -0.70) |

Fitted lines (ordinary least squares across groups; log of consumption):
- Grade 8+ against log consumption: slope 0.0150 per point (95% interval 0.0124 to 0.0181), R-squared 0.61. Read as: groups with 10 points more adults at grade 8+ have about 16% higher consumption per person on average (about 20% for 10 points of literacy). That is a statement about groups, not an effect of schooling.
- Grade 8+ against food share: -2.4 points of food share per +10 points of grade 8+ (R-squared 0.31). Against PPI: -2.7 points per +10 points (R-squared 0.48).
- Food share is the loosest link (R-squared 0.26 to 0.31), PPI and consumption the tightest. The PPI is partly built from the male head's job type and farmland ownership (Annex B questions 2 and 10), so its link to schooling may run partly through those.

**Is schooling more closely linked to outcomes than literacy? No.** Aligned for direction, the grade-8 correlation minus the literacy correlation is -0.06 for consumption (-0.14 to 0.01), +0.03 for food share (-0.08 to 0.15) and -0.04 for PPI (-0.13 to 0.03). All intervals include or nearly include zero: no clear difference. Literacy is at least as closely linked, slightly more for consumption (and more clearly so once extreme groups are removed: -0.10, interval -0.22 to -0.002). The two education measures are also very close to each other across groups (0.82), and differ in age base (adults 18+ vs age 6+), so this is not a clean test of "schooling vs literacy".

## 4. Robustness (rho for grade 8+ / literacy)

| Set of groups | n | Consumption | Food share | PPI |
| ------------- | - | ----------- | ---------- | --- |
| All groups | 88 | 0.76 / 0.82 | -0.60 / -0.57 | -0.75 / -0.79 |
| Without Marwadi | 87 | 0.75 / 0.82 | -0.59 / -0.56 | -0.74 / -0.79 |
| Without extreme groups* | 75 | 0.67 / 0.77 | -0.47 / -0.45 | -0.73 / -0.76 |
| Without groups flagged for high published error** | 73 | 0.76 / 0.81 | -0.54 / -0.48 | -0.73 / -0.79 |
| Without groups with education error 0.20 or more*** | 86 | 0.75 / 0.81 | -0.58 / -0.54 | -0.74 / -0.78 |
| Without Marwadi, extreme and high-error groups | 63 | 0.68 / 0.77 | -0.41 / -0.37 | -0.73 / -0.78 |

Dropping any single group moves the grade-8 correlation with consumption only between 0.75 and 0.78.
Result: the links hold in every set. The food-share link is the one that shrinks most (to about -0.4 in the strictest set, interval still below zero: -0.59 to -0.20).
\* Outside Tukey fences (1.5 x interquartile range) on consumption (Gurung, Newar, Brahmin-HB, Thakali, Marwadi), food share (Musahar, Chamar, Santhal, Koche, Kisan, Bote) or PPI (Musahar, Dusadh, Chamar, Byasi): 13 groups.
\*\* The report publishes sampling errors for 24 groups only; 15 of them have a relative error of 0.30 or more on at least one variable, mostly toilet, health access or non-farm income, not education. The other 64 groups cannot be checked this way, so this set only removes the groups known to be uncertain.
\*\*\* Musahar and Dusadh/Paswan/Pasi, whose published relative error on literacy or grade-8 completion is 0.20 or more. No group reaches 0.30 on those two education variables.

## 5. Within the broad social groups

Broad groups with fewer than 8 groups are skipped: Hill Dalit (5), Hill Chhetri (3), Madhesi Brahmin/Chhetri (3), Hill Brahmin (1), and Newar, Muslim and Marwadi (three separate single groups, not one social group).

| Broad group | n | Grade 8+ vs consumption | vs food share | vs PPI |
| ----------- | - | ----------------------- | ------------- | ------ |
| Mountain/Hill Janajati | 28 | 0.62 (0.30 to 0.81) | -0.25 (-0.62 to 0.18) | -0.52 (-0.77 to -0.17) |
| Madhesi Other Castes | 24 | 0.75 (0.43 to 0.92) | -0.64 (-0.83 to -0.32) | -0.93 (-0.98 to -0.81) |
| Tarai Janajati | 12 | 0.87 (0.50 to 0.99) | -0.89 (-1.00 to -0.55) | -0.66 (-0.87 to -0.23) |
| Madhesi Dalit | 9 | 0.77 (0.11 to 1.00) | -0.70 (-1.00 to -0.03) | -0.47 (-0.98 to 0.33) |
| **Pooled within the four** | 73 | **0.68** (0.53 to 0.79) | **-0.54** (-0.69 to -0.32) | **-0.65** (-0.78 to -0.48) |

The link is not only between broad groups. After taking out each broad group's average position, the pooled correlations (0.68, -0.54, -0.65) are a little weaker than the 88-group ones but clearly present. The weak spots: Mountain/Hill Janajati food share (interval includes zero) and Madhesi Dalit (9 groups, very wide intervals, PPI interval includes zero). With literacy the pattern is the same (see `fact_sis2018_education_outcome_correlations.csv`). Between the 8 broad groups (means) the correlations are higher (0.91, -0.79, -0.95), but with 8 points that is descriptive only and has no interval. Hill versus Tarai region is not separated here beyond the survey's own social groups.

## 6-7. Groups furthest from the pattern (grade 8+ against log consumption)

Residual = observed consumption relative to what the fitted line predicts at that group's schooling. Eight in each direction (`fact_sis2018_furthest_from_pattern.csv`).

Better off than schooling suggests: Thakali (+105%, residual 3.6 standard deviations), Yholmo (+72%), Sherpa (+49%), Gurung (+44%), Baramu (+39%), Gaine (+34%), Chhantyal (+34%), Newar (+33%).
Worse off than schooling suggests: Raji (-34%), Mali (-27%), Kayastha (-26%), Thakuri (-25%), Teli (-23%), Byasi (-22%), Munda/Mudiyari (-22%), Haluwai (-21%).

- Six of the eight "better off" groups are Mountain/Hill Janajati. Four of the eight "worse off" groups are Madhesi castes (Mali, Kayastha, Teli, Haluwai); Raji, Byasi and Munda are Janajati, Thakuri is a Hill Chhetri group.
- Not every group is off the line on every outcome (see the follow-up below for the groups named as strong exceptions): the same direction on food share and PPI holds for 4 of the 8 better-off groups (Yholmo, Sherpa, Baramu, Newar) and 3 of the 8 worse-off groups (Kayastha, Thakuri, Munda/Mudiyari) (column `same_direction_on_food_and_ppi`). Raji, for example, is below the line on consumption but above on food share.
- Beside each group the file shows land owned, women owning land, sharecropping, the three main occupation shares and out-migration for work, each with its rank among the 88. They are context only. For example, Thakali has a high non-farm occupation share (87%) and Baramu a high farm share (92.5%): the better-off group list does not share one pattern, and none of this is offered as an explanation.
- Several are flagged: Thakali, Gurung, Newar, Byasi are also extreme on an outcome; Sherpa and Thakuri carry a high-error flag on some other variable (not education); Teli has published errors but none flagged high.

## 8. Male and female schooling (Annex 4.4, adults 18+)

- Men have higher grade-8+ completion than women in 87 of 88 groups; the only exception is Lepcha (female 26.2, male 22.7). Median gap 15.4 points (range -3.5 to 35.6); 63 groups have a gap of 10 points or more and 32 of 20 or more. Median female-to-male ratio (printed) 0.64.
- Largest gaps: Teli (35.6), Rajput-MBC (34.9), Brahmin-MBC (32.3), Yadav (32.0). Median gap by broad group: Madhesi Brahmin/Chhetri 32.3, Madhesi OC 24.4, Hill Brahmin 19.2, Hill Chhetri 16.4, Madhesi Dalit 13.6, Mountain/Hill and Tarai Janajati 11.4, Hill Dalit 4.7 (broad groups with 1 to 5 groups: read with care).
- Compared with the same household outcomes (not split by sex): women's grade-8 completion tracks consumption more closely than men's (rho 0.80 vs 0.71; difference 0.09, interval 0.00 to 0.19) and PPI more closely (-0.82 vs -0.67; difference 0.15, interval 0.07 to 0.25). For food share there is no difference (-0.58 vs -0.58). So across groups the women's figure lines up somewhat better with household PPI; for consumption the difference is borderline (see the follow-up below). This is a descriptive pattern; it does not show that women's schooling matters more.
- The size of the gap itself is weakly linked to outcomes: with consumption 0.19 (-0.01 to 0.36), food share -0.21 (-0.41 to -0.01), PPI -0.09 (-0.27 to 0.10). Mostly close to null.

## Weak spots

- 88 groups with a design sample of 200 households each; sampling errors are published for 24 groups only, so most points have unknown error. Differences of a few points between groups are not reliable.
- Groups are treated equally, whatever their population size.
- Education (individual-level, adults 18+ or age 6+) and outcomes (household-level) come from the same survey and the same households; shared reporting or sampling error can raise correlations.
- The PPI is partly built from occupation and land answers and is a model, not measured poverty. Food share and PPI links rest on percentages that have narrow ranges for some groups.
- The group matching to census names is not used in this analysis.
- Consumption values come from one survey year and no price adjustment issue arises (2018 only).

## Follow-up: paired difference, residuals by broad group, strong exceptions

### A. Female minus male schooling: is the difference clearly different from zero?
Paired bootstrap over groups (same resamples for both correlations; 5,000). Difference = female correlation minus male correlation, direction-aligned so that positive means women's schooling lines up more closely with being better off.

| Outcome | Male | Female | Female minus male (95% interval) | Resamples above zero | Clearly different from zero? |
| ------- | ---- | ------ | -------------------------------- | -------------------- | ---------------------------- |
| Consumption | 0.71 | 0.80 | +0.09 (0.00 to 0.19) | 97.5% | **Borderline.** The lower end is 0.00 (0.002 in one run, -0.000 in a repeat with different resamples). |
| Food share | 0.58 | 0.58 | +0.00 (-0.11 to 0.12) | 53% | **No** |
| PPI | 0.67 | 0.82 | +0.15 (0.06 to 0.25) | 100% | **Yes**, in every set below |

Robustness (`fact_sis2018_female_vs_male_schooling_paired_difference.csv`): without Marwadi the results are the same (consumption +0.09, PPI +0.15); without the 13 extreme groups consumption becomes +0.13 (0.00 to 0.27, borderline) and PPI +0.18; in the strictest set (63 groups) consumption is +0.10 (-0.06 to 0.26, not clear), food share -0.01, PPI +0.19 (0.06 to 0.35). So only the PPI result is firm. The PPI is the measure partly built from occupation and farmland answers, so even that is a pattern across groups, not evidence about women's schooling.

### B. Average residual by broad social group
Residual = the group's observed value relative to the fitted line of grade-8 completion (all 88 groups). Consumption residuals are shown as the average % above or below the line (geometric mean; positive = higher consumption than the line). Intervals are bootstrap intervals over groups and are given only for broad groups with at least 8 groups. Residuals sum to zero over all 88, so these averages show which broad groups sit above or below the overall line.

| Broad group | n groups | Consumption vs line | Food share (points, positive = better off) | PPI (points, positive = better off) |
| ----------- | -------- | ------------------- | ------------------------------------------ | ----------------------------------- |
| Mountain/Hill Janajati | 28 | **+13.9%** (log 0.130; 0.043 to 0.214) | +2.5 (0.9 to 4.1) | +1.5 (-0.7 to 3.2) |
| Madhesi Other Castes | 24 | **-8.1%** (-0.124 to -0.044) | +1.7 (0.3 to 3.0) | -1.1 (-2.0 to -0.3) |
| Tarai Janajati | 12 | **-10.9%** (-0.163 to -0.066) | -8.1 (-12.5 to -4.0) | +2.2 (0.4 to 4.0) |
| Madhesi Dalit | 9 | -4.3% (-0.126 to 0.054) | -1.1 (-4.7 to 2.2) | -3.1 (-7.4 to 1.2) |
| Hill Dalit | 5 | +11.7% (range -5% to +34%; 3 of 5 above the line) | +3.4 (range -3.2 to 9.2) | +0.5 (range -4.1 to 5.7) |
| Hill Chhetri | 3 | -3.5% | +1.0 | -1.8 |
| Madhesi Brahmin/Chhetri | 3 | -17.1% (all 3 below) | -6.1 | -3.1 |
| Hill Brahmin / Newar / Muslim / Marwadi | 1 each | +16.3% / +33.3% / -0.9% / -13.7% | | |

- **Dalit groups: no stable conclusion.** Madhesi Dalit (9 groups) average -4.3% with an interval that includes zero; Hill Dalit (5 groups) +11.7% with a range running from below to above the line, and no interval can be given. On food share and PPI the intervals for Madhesi Dalit include zero and Hill Dalit has too few groups. The signs also flip with the education measure: against literacy the Madhesi Dalit average is +9.6% (0.01 to 0.17 in log terms) and the Hill Dalit average -8.9%. Neither group can be called above or below the line.
- The clearer results are for the large groups: Mountain/Hill Janajati sit above the line on consumption (20 of 28 groups above) and Madhesi Other Castes and Tarai Janajati below it (3 of 24 and 1 of 12 above). The Tarai Janajati result holds with literacy (-14.9%) but the Madhesi Other Castes and Mountain/Hill Janajati ones do not (+1.0% and +2.9% with intervals including zero), so they depend on which education measure is used.
- Tarai Janajati are below the line on consumption and food share but above it on PPI: the three outcomes disagree here.
- Same schooling, different living standards across broad groups may reflect region, prices, sampling and survey year-specific effects; nothing here says why.

### C. Strong exceptions among the 16 furthest groups
A group is named a strong exception only if it is off the line in the same direction on all three outcomes (consumption, food share, PPI). Sign is the test, so "off the line" can be a small distance; the smallest standardised residual of the three is shown.

| Group | Direction | Consumption z | Food share z | PPI z | Note |
| ----- | --------- | ------------- | ------------ | ----- | ---- |
| Baramu (M/HJ) | better off | +1.65 | +1.30 | +1.68 | all clearly off the line |
| Yholmo (M/HJ) | better off | +2.72 | +1.04 | +1.27 | all clearly off the line |
| Sherpa (M/HJ) | better off | +2.00 | +0.85 | +0.73 | all clearly off the line (high-error flag on other variables) |
| Kayastha (MBC) | worse off | -1.52 | -1.11 | -1.03 | all clearly off the line |
| Newar | better off | +1.44 | 0.00 | +0.69 | food share on the line: marginal |
| Thakuri (HC) | worse off | -1.42 | -0.04 | -0.65 | food share on the line: marginal |
| Munda/Mudiyari (TJ) | worse off | -1.26 | -1.54 | -0.17 | PPI near the line: marginal |

Seven groups meet the same-direction test; four of them (Baramu, Yholmo, Sherpa, Kayastha) are clearly off the line on all three (every standardised residual above 0.7). The other nine of the 16 are **not** strong exceptions, including the two largest: Thakali (+105% on consumption, but food share and PPI close to or against the line) and Raji (-34%, but food share clearly the other way). Byasi's -22% comes with a PPI residual of -4.7 sd, because its PPI rose from 2012 to 2018 while nearly all others fell, an oddity in the source printed as is. Context columns (land, sharecropping, occupation, migration) remain in `fact_sis2018_furthest_from_pattern.csv`, beside the results and not as explanations.
