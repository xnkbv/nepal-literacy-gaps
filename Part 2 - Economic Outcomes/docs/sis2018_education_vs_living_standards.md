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
- Not every group is off the line on every outcome: the same direction on food share and PPI holds for 4 of the 8 better-off groups (Yholmo, Sherpa, Baramu, Newar) and 3 of the 8 worse-off groups (Kayastha, Thakuri, Munda/Mudiyari) (column `same_direction_on_food_and_ppi`). Raji, for example, is below the line on consumption but above on food share.
- Beside each group the file shows land owned, women owning land, sharecropping, the three main occupation shares and out-migration for work, each with its rank among the 88. They are context only. For example, Thakali has a high non-farm occupation share (87%) and Baramu a high farm share (92.5%): the better-off group list does not share one pattern, and none of this is offered as an explanation.
- Several are flagged: Thakali, Gurung, Newar, Byasi are also extreme on an outcome; Sherpa and Thakuri carry a high-error flag on some other variable (not education); Teli has published errors but none flagged high.

## 8. Male and female schooling (Annex 4.4, adults 18+)

- Men have higher grade-8+ completion than women in 87 of 88 groups; the only exception is Lepcha (female 26.2, male 22.7). Median gap 15.4 points (range -3.5 to 35.6); 63 groups have a gap of 10 points or more and 32 of 20 or more. Median female-to-male ratio (printed) 0.64.
- Largest gaps: Teli (35.6), Rajput-MBC (34.9), Brahmin-MBC (32.3), Yadav (32.0). Median gap by broad group: Madhesi Brahmin/Chhetri 32.3, Madhesi OC 24.4, Hill Brahmin 19.2, Hill Chhetri 16.4, Madhesi Dalit 13.6, Mountain/Hill and Tarai Janajati 11.4, Hill Dalit 4.7 (broad groups with 1 to 5 groups: read with care).
- Compared with the same household outcomes (not split by sex): women's grade-8 completion tracks consumption more closely than men's (rho 0.80 vs 0.71; difference 0.09, interval 0.00 to 0.19) and PPI more closely (-0.82 vs -0.67; difference 0.15, interval 0.07 to 0.25). For food share there is no difference (-0.58 vs -0.58). So across groups the women's figure lines up somewhat better with household living standards. This is a descriptive pattern; it does not show that women's schooling matters more.
- The size of the gap itself is weakly linked to outcomes: with consumption 0.19 (-0.01 to 0.36), food share -0.21 (-0.41 to -0.01), PPI -0.09 (-0.27 to 0.10). Mostly close to null.

## Weak spots

- 88 groups with a design sample of 200 households each; sampling errors are published for 24 groups only, so most points have unknown error. Differences of a few points between groups are not reliable.
- Groups are treated equally, whatever their population size.
- Education (individual-level, adults 18+ or age 6+) and outcomes (household-level) come from the same survey and the same households; shared reporting or sampling error can raise correlations.
- The PPI is partly built from occupation and land answers and is a model, not measured poverty. Food share and PPI links rest on percentages that have narrow ranges for some groups.
- The group matching to census names is not used in this analysis.
- Consumption values come from one survey year and no price adjustment issue arises (2018 only).
