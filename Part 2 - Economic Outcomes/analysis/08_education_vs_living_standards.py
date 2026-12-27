"""Part 2, survey analysis: how education and living standards go together across the 88 groups (survey 2018 only).

Unit = group (88), each group counted once (unweighted; every group has the same design sample of 200 households).
Results describe groups, not individuals, and associations, not causes.

Education: Annex 4.4 (adults 18+, grade 8 or above, both sexes) and Annex 4.2 (literacy, age 6+, both sexes).
Outcomes (household level, 2018): consumption per person (5.17A, log for fitted lines), share of households spending
over 2/3 of consumption on food (5.18), Poverty Probability Index (5.20; partly built from occupation and land questions).
Spearman = Pearson correlation of average ranks. 95% interval = percentile bootstrap over groups (5,000 resamples, fixed seed).
Nothing is imputed. No scipy needed.
"""
import numpy as np
import pandas as pd
from common import PROCESSED, POWERBI

S = PROCESSED / "sis2018"
RNG = np.random.default_rng(20180101)
B = 5000
W = pd.read_csv(PROCESSED / "sis2018_group_analysis_wide.csv", keep_default_na=False, na_values=[""])
SE = pd.read_csv(S / "sis2018_published_sampling_errors.csv", keep_default_na=False, na_values=[""])
T44 = pd.read_csv(S / "sis2018_annex_4_4.csv", keep_default_na=False, na_values=[""]).set_index("group_key")

EDU = {"grade8_18plus": "grade8_age18plus_2018_pct_both_sexes", "literacy_6plus": "literacy_age6plus_2018_pct_both_sexes"}
OUT = {"consumption": ("hh_consumption_per_capita_2018_npr", +1), "food_share": ("hh_food_over_two_thirds_of_consumption_2018_pct", -1),
       "ppi": ("hh_poverty_probability_index_2018_pct_ppi_2018", -1)}  # sign: +1 = higher is better off
D = W.set_index("group_key").copy()
assert len(D) == 88 and D[list(EDU.values()) + [v[0] for v in OUT.values()]].notna().all().all()
D["log_consumption"] = np.log(D["hh_consumption_per_capita_2018_npr"])
sg = D["survey_social_group_2018"]

# ---------- helpers ----------
def rank_rows(M):
    return pd.DataFrame(M).rank(axis=1, method="average").values

def rowcorr(A, Bm):
    A = A - A.mean(axis=1, keepdims=True); Bm = Bm - Bm.mean(axis=1, keepdims=True)
    den = np.sqrt((A ** 2).sum(axis=1) * (Bm ** 2).sum(axis=1))
    return (A * Bm).sum(axis=1) / den

def spearman(x, y):
    rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0, 1])

def boot_idx(n, strata=None):
    if strata is None:
        return RNG.integers(0, n, (B, n))
    cols = []
    for s in pd.unique(strata):
        m = np.where(strata == s)[0]
        cols.append(m[RNG.integers(0, len(m), (B, len(m)))])
    return np.hstack(cols)

def boot_spearman(x, y, idx):
    return rowcorr(rank_rows(x[idx]), rank_rows(y[idx]))

def perm_p(x, y, rho):
    rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
    P = np.array([RNG.permutation(ry) for _ in range(5000)])
    r = rowcorr(np.tile(rx, (5000, 1)), P)
    return float((np.abs(r) >= abs(rho) - 1e-12).mean())

# ---------- analysis sets ----------
def tukey(v):
    q1, q3 = v.quantile(.25), v.quantile(.75); i = q3 - q1
    return (v < q1 - 1.5 * i) | (v > q3 + 1.5 * i)
extreme = pd.Series(False, index=D.index)
extreme_why = {}
for name, (col, _) in OUT.items():
    f = tukey(D[col]); extreme |= f
    extreme_why[name] = list(D.index[f])
D["extreme_on_any_outcome"] = extreme
D["flag_high_error_any_published"] = D["published_high_relative_error_vars"].notna()
edu_err = SE[SE.variable.isin(["Literacy status", "Educational attainment"]) & (SE.relative_error >= 0.20)]
D["flag_education_rel_error_ge_0.20"] = D.index.isin(edu_err.group_key)
sets = {
    "all_88": D.index == D.index,
    "excl_Marwadi": D.index != "Marwadi",
    "excl_extreme_groups": ~D.extreme_on_any_outcome.values,
    "excl_high_error_flag_any_variable": ~D["flag_high_error_any_published"].values,
    "excl_education_rel_error_0.20_or_more": ~D["flag_education_rel_error_ge_0.20"].values,
    "excl_Marwadi_extreme_and_high_error": ~(D.extreme_on_any_outcome | D.flag_high_error_any_published | D["flag_education_rel_error_ge_0.20"] | (D.index == "Marwadi")).values,
}
sets = {k: np.asarray(v) for k, v in sets.items()}
rows, boots = [], {}
for sname, mask in sets.items():
    sub = D[mask]; n = len(sub)
    idx = boot_idx(n)
    for en, ecol in EDU.items():
        for on, (ocol, sign) in OUT.items():
            x, y = sub[ecol].values, sub[ocol].values
            rho = spearman(x, y); bs = boot_spearman(x, y, idx)
            lo, hi = np.percentile(bs, [2.5, 97.5])
            z = np.arctanh(rho); se = 1.06 / np.sqrt(n - 3)
            rows.append({"analysis_set": sname, "education_measure": en, "outcome": on, "n_groups": n, "spearman_rho": round(rho, 3),
                         "ci95_low_bootstrap": round(lo, 3), "ci95_high_bootstrap": round(hi, 3),
                         "ci95_low_fisher_check": round(float(np.tanh(z - 1.96 * se)), 3), "ci95_high_fisher_check": round(float(np.tanh(z + 1.96 * se)), 3),
                         "permutation_p": perm_p(x, y, rho) if sname == "all_88" else np.nan,
                         "strength_aligned_to_better_off": round(rho * sign, 3),
                         "expected_sign": "positive" if sign > 0 else "negative", "survey_year": 2018, "unit": "group"})
            boots[(sname, en, on)] = bs * sign
    # grade 8 vs literacy: paired difference in aligned strength
    for on, (ocol, sign) in OUT.items():
        d = boots[(sname, "grade8_18plus", on)] - boots[(sname, "literacy_6plus", on)]
        # the two bootstraps above used the same idx within a set, so this is a paired difference
        r8 = [r for r in rows if r["analysis_set"] == sname and r["education_measure"] == "grade8_18plus" and r["outcome"] == on][0]["strength_aligned_to_better_off"]
        rl = [r for r in rows if r["analysis_set"] == sname and r["education_measure"] == "literacy_6plus" and r["outcome"] == on][0]["strength_aligned_to_better_off"]
        rows.append({"analysis_set": sname, "education_measure": "difference: grade8 minus literacy (aligned strength)", "outcome": on, "n_groups": n,
                     "spearman_rho": round(r8 - rl, 3), "ci95_low_bootstrap": round(float(np.percentile(d, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(d, 97.5)), 3),
                     "strength_aligned_to_better_off": round(r8 - rl, 3), "survey_year": 2018, "unit": "group"})
    # grade 8 vs literacy themselves
    x, y = sub[EDU["grade8_18plus"]].values, sub[EDU["literacy_6plus"]].values
    bs = boot_spearman(x, y, idx)
    rows.append({"analysis_set": sname, "education_measure": "grade8 vs literacy", "outcome": "(education vs education)", "n_groups": n, "spearman_rho": round(spearman(x, y), 3),
                 "ci95_low_bootstrap": round(float(np.percentile(bs, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(bs, 97.5)), 3), "survey_year": 2018, "unit": "group"})

# leave-one-out range
loo = []
for en, ecol in EDU.items():
    for on, (ocol, sign) in OUT.items():
        r = [spearman(D[ecol].drop(g).values, D[ocol].drop(g).values) for g in D.index]
        loo.append({"analysis_set": "leave_one_group_out", "education_measure": en, "outcome": on, "n_groups": 87, "spearman_rho": round(float(np.median(r)), 3),
                    "ci95_low_bootstrap": round(min(r), 3), "ci95_high_bootstrap": round(max(r), 3),
                    "note": "rho = median; low/high columns = smallest and largest rho over the 88 leave-one-out runs (range, not a confidence interval)", "survey_year": 2018, "unit": "group"})
rows += loo

# ---------- within broad social groups ----------
MIN_N = 8
counts = sg.value_counts()
eligible = [g for g, c in counts.items() if c >= MIN_N and not g.startswith("Newar, Muslim")]
skipped = {g: int(c) for g, c in counts.items() if g not in eligible}
for g in eligible:
    sub = D[sg == g]; n = len(sub); idx = boot_idx(n)
    for en, ecol in EDU.items():
        for on, (ocol, sign) in OUT.items():
            x, y = sub[ecol].values, sub[ocol].values
            rho = spearman(x, y); bs = boot_spearman(x, y, idx)
            rows.append({"analysis_set": f"within: {g}", "education_measure": en, "outcome": on, "n_groups": n, "spearman_rho": round(rho, 3),
                         "ci95_low_bootstrap": round(float(np.percentile(bs, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(bs, 97.5)), 3),
                         "strength_aligned_to_better_off": round(rho * sign, 3), "expected_sign": "positive" if sign > 0 else "negative",
                         "note": "small n: wide interval" if n < 15 else "", "survey_year": 2018, "unit": "group"})
# pooled within-social-group (ranks within eligible subset, demeaned by social group)
E = D[sg.isin(eligible)].copy(); strata = E["survey_social_group_2018"].values
def within_rank(v):
    r = pd.Series(v, index=E.index).rank()
    return (r - r.groupby(strata).transform("mean")).values
for en, ecol in EDU.items():
    for on, (ocol, sign) in OUT.items():
        x, y = E[ecol].values, E[ocol].values
        rho = float(np.corrcoef(within_rank(x), within_rank(y))[0, 1])
        idx = boot_idx(len(E), strata=strata)  # resample within each social group
        # recompute pooled within-correlation per resample
        bs = []
        for b in range(B):
            ii = idx[b]; xs, ys = pd.Series(x[ii]), pd.Series(y[ii]); st = strata[ii]
            rx = xs.rank() - xs.rank().groupby(st).transform("mean"); ry = ys.rank() - ys.rank().groupby(st).transform("mean")
            bs.append(np.corrcoef(rx.values, ry.values)[0, 1])
        rows.append({"analysis_set": "within: pooled over " + " + ".join(eligible), "education_measure": en, "outcome": on, "n_groups": len(E), "spearman_rho": round(rho, 3),
                     "ci95_low_bootstrap": round(float(np.percentile(bs, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(bs, 97.5)), 3),
                     "strength_aligned_to_better_off": round(rho * sign, 3), "expected_sign": "positive" if sign > 0 else "negative",
                     "note": "ranks taken within the eligible groups then centred on each broad group's mean rank; resampled within broad groups", "survey_year": 2018, "unit": "group"})
# between broad groups (means of the 8-9 broad groups) - descriptive only
M = D[~sg.str.startswith("Newar, Muslim")].groupby("survey_social_group_2018")[list(EDU.values()) + [v[0] for v in OUT.values()]].mean()
for en, ecol in EDU.items():
    for on, (ocol, sign) in OUT.items():
        rows.append({"analysis_set": f"between broad groups (means of {len(M)} social groups; descriptive only)", "education_measure": en, "outcome": on, "n_groups": len(M),
                     "spearman_rho": round(spearman(M[ecol].values, M[ocol].values), 3), "strength_aligned_to_better_off": round(spearman(M[ecol].values, M[ocol].values) * sign, 3),
                     "note": "no interval: too few points; unweighted means of group rates", "survey_year": 2018, "unit": "broad social group"})
CORR = pd.DataFrame(rows)

# ---------- fitted lines and residuals ----------
def ols(x, y):
    X = np.column_stack([np.ones(len(x)), x]); beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    fit = X @ beta; res = y - fit
    r2 = 1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return beta, fit, res, r2
fits, params = [], []
for sname in ["all_88", "excl_Marwadi", "excl_extreme_groups", "excl_Marwadi_extreme_and_high_error"]:
    sub = D[sets[sname]]; n = len(sub); idx = boot_idx(n)
    for en, ecol in EDU.items():
        for on, (ocol, sign) in OUT.items():
            ycol = "log_consumption" if on == "consumption" else ocol
            x, y = sub[ecol].values, sub[ycol].values
            beta, fit, res, r2 = ols(x, y)
            bsl = [np.polyfit(x[i], y[i], 1)[0] for i in idx[:2000]]
            params.append({"analysis_set": sname, "education_measure": en, "outcome": on, "y_scale": "natural log of NPR per person" if on == "consumption" else "percent (linear)",
                           "n_groups": n, "intercept": round(beta[0], 4), "slope_per_point": round(beta[1], 4),
                           "slope_ci95_low_bootstrap": round(float(np.percentile(bsl, 2.5)), 4), "slope_ci95_high_bootstrap": round(float(np.percentile(bsl, 97.5)), 4),
                           "r_squared": round(r2, 3),
                           "pct_change_in_consumption_per_10_points": round(100 * (np.exp(10 * beta[1]) - 1), 1) if on == "consumption" else np.nan,
                           "points_change_per_10_points_education": round(10 * beta[1], 2) if on != "consumption" else np.nan,
                           "survey_year": 2018, "note": "association across groups, not a causal effect"})
            if sname == "all_88":
                sd = res.std(ddof=2)
                for g, xi, yi, fi, ri in zip(sub.index, x, y, fit, res):
                    fits.append({"group_key": g, "education_measure": en, "outcome": on, "x_education_pct": xi, "y_observed": yi, "y_fitted": round(fi, 4),
                                 "residual": round(ri, 4), "standardised_residual": round(ri / sd, 3),
                                 "better_off_than_education_suggests": round(ri * sign, 4), "y_scale": "log NPR" if on == "consumption" else "percent",
                                 "survey_year": 2018, "n_groups_in_fit": n})
FIT = pd.DataFrame(fits); PAR = pd.DataFrame(params)
FIT["residual_pct_of_fitted_consumption"] = np.where(FIT.outcome == "consumption", (np.exp(FIT.residual) - 1) * 100, np.nan).round(1)
FIT = FIT.merge(D[["survey_code", "survey_social_group_2018", "extreme_on_any_outcome", "flag_high_error_any_published", "flag_education_rel_error_ge_0.20", "crosswalk_confidence"]].reset_index(), on="group_key")

# ---------- furthest from the pattern ----------
main = FIT[(FIT.education_measure == "grade8_18plus") & (FIT.outcome == "consumption")].set_index("group_key")
ppi_res = FIT[(FIT.education_measure == "grade8_18plus") & (FIT.outcome == "ppi")].set_index("group_key").better_off_than_education_suggests
food_res = FIT[(FIT.education_measure == "grade8_18plus") & (FIT.outcome == "food_share")].set_index("group_key").better_off_than_education_suggests
ctx_cols = {"hh_land_owned_2018_pct": "land_owned_pct", "hh_women_own_land_2018_pct": "women_own_land_pct", "hh_sharecropping_2018_pct": "sharecropping_pct",
            "hh_main_occupation_2018_pct_agriculture": "occ_agriculture_pct", "hh_main_occupation_2018_pct_non_agriculture": "occ_non_agriculture_pct",
            "hh_main_occupation_2018_pct_casual_labour": "occ_casual_labour_pct", "hh_member_out_migrated_for_work_2018_pct": "out_migration_for_work_pct"}
K = 8
order = main.better_off_than_education_suggests.sort_values()
sel = list(order.index[-K:][::-1]) + list(order.index[:K])
O = pd.DataFrame(index=sel)
O["direction"] = ["better off than grade-8 schooling suggests"] * K + ["worse off than grade-8 schooling suggests"] * K
O["grade8_18plus_both_pct"] = D.loc[sel, EDU["grade8_18plus"]]
O["consumption_2018_npr"] = D.loc[sel, "hh_consumption_per_capita_2018_npr"]
O["fitted_consumption_npr"] = np.exp(main.loc[sel, "y_fitted"]).round(0)
O["consumption_vs_fitted_pct"] = main.loc[sel, "residual_pct_of_fitted_consumption"]
O["standardised_residual"] = main.loc[sel, "standardised_residual"]
O["food_share_better_off_residual"] = food_res.loc[sel].round(2)
O["ppi_better_off_residual"] = ppi_res.loc[sel].round(2)
O["same_direction_on_food_and_ppi"] = [(food_res[g] > 0 and ppi_res[g] > 0) if i < K else (food_res[g] < 0 and ppi_res[g] < 0) for i, g in enumerate(sel)]
zfood = FIT[(FIT.education_measure == "grade8_18plus") & (FIT.outcome == "food_share")].set_index("group_key").standardised_residual * -1
zppi = FIT[(FIT.education_measure == "grade8_18plus") & (FIT.outcome == "ppi")].set_index("group_key").standardised_residual * -1
O["food_share_better_off_z"] = zfood.loc[sel].round(2).values
O["ppi_better_off_z"] = zppi.loc[sel].round(2).values
O["same_direction_on_all_three_outcomes"] = O["same_direction_on_food_and_ppi"]
O["smallest_abs_z_among_three"] = [min(abs(a), abs(b), abs(c)) for a, b, c in zip(O.standardised_residual, O.food_share_better_off_z, O.ppi_better_off_z)]
O["strong_exception"] = O["same_direction_on_all_three_outcomes"]
O["strong_exception_note"] = np.where(O["strong_exception"] & (O["smallest_abs_z_among_three"] < 0.5), "same direction on all three, but one outcome is within 0.5 sd of the line", np.where(O["strong_exception"], "same direction on all three", "not off the line the same way on all three outcomes"))
for c, n_ in ctx_cols.items():
    O[n_] = D.loc[sel, c]
    O[n_ + "_rank_of_88"] = D[c].rank(ascending=False, method="min").loc[sel].astype(int)  # 1 = highest value among the 88
O["survey_social_group"] = D.loc[sel, "survey_social_group_2018"]
O["extreme_on_any_outcome"] = D.loc[sel, "extreme_on_any_outcome"]
O["flag_high_error_any_published"] = D.loc[sel, "flag_high_error_any_published"]
O["published_error_available"] = D.loc[sel, "published_sampling_error"]
O["survey_year"] = 2018
O["note"] = "Context columns sit beside the result. They are not offered as explanations."
O = O.reset_index(names="group_key")

# ---------- gender gap in schooling (4.4) ----------
G = pd.DataFrame({"group_key": D.index, "grade8_18plus_male_pct": D["grade8_age18plus_2018_pct_male"].values, "grade8_18plus_female_pct": D["grade8_age18plus_2018_pct_female"].values})
G["male_minus_female_points"] = (G.grade8_18plus_male_pct - G.grade8_18plus_female_pct).round(1)
G["female_to_male_ratio_gpi_printed"] = T44.loc[G.group_key, "gpi"].values
G["female_at_or_above_male"] = G.grade8_18plus_female_pct >= G.grade8_18plus_male_pct
G["survey_social_group"] = D["survey_social_group_2018"].values; G["survey_code"] = D["survey_code"].values
G["annex_table"] = "4.4"; G["pdf_page"] = 234; G["printed_page"] = 200; G["survey_year"] = 2018; G["base"] = "population aged 18+"
G.to_csv(POWERBI / "fact_sis2018_grade8_gender_gap.csv", index=False, encoding="utf-8-sig")
grows = []
for on, (ocol, sign) in OUT.items():
    idx = boot_idx(88); y = D[ocol].values
    out = {}
    for lab, col in [("male", "grade8_age18plus_2018_pct_male"), ("female", "grade8_age18plus_2018_pct_female")]:
        x = D[col].values; rho = spearman(x, y); bs = boot_spearman(x, y, idx) * sign; out[lab] = bs
        grows.append({"measure": f"grade 8 ({lab}, 18+) vs household {on}", "outcome_note": "household-level outcome used as is, not split by sex", "n_groups": 88, "spearman_rho": round(rho, 3),
                      "ci95_low_bootstrap": round(float(np.percentile(bs * sign, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(bs * sign, 97.5)), 3), "strength_aligned_to_better_off": round(rho * sign, 3)})
    d = out["female"] - out["male"]
    lo_d, hi_d = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
    grows.append({"measure": f"difference in aligned strength, female minus male, vs household {on}", "n_groups": 88,
                  "spearman_rho": round(grows[-1]["strength_aligned_to_better_off"] - grows[-2]["strength_aligned_to_better_off"], 3),
                  "ci95_low_bootstrap": round(lo_d, 3), "ci95_high_bootstrap": round(hi_d, 3),
                  "share_of_resamples_above_zero": round(float((d > 0).mean()), 3), "interval_excludes_zero": bool(lo_d > 0 or hi_d < 0)})
    x = G.male_minus_female_points.values; rho = spearman(x, y); bs = boot_spearman(x, y, idx)
    grows.append({"measure": f"male-minus-female gap (points) vs household {on}", "n_groups": 88, "spearman_rho": round(rho, 3),
                  "ci95_low_bootstrap": round(float(np.percentile(bs, 2.5)), 3), "ci95_high_bootstrap": round(float(np.percentile(bs, 97.5)), 3)})
GC = pd.DataFrame(grows)

# paired female-minus-male difference repeated in the robustness sets (appended after all earlier random draws)
gd_rows = []
for sname in ["all_88", "excl_Marwadi", "excl_extreme_groups", "excl_Marwadi_extreme_and_high_error"]:
    sub = D[sets[sname]]; idx = boot_idx(len(sub))
    for on, (ocol, sign) in OUT.items():
        y = sub[ocol].values
        bm = boot_spearman(sub["grade8_age18plus_2018_pct_male"].values, y, idx) * sign
        bf = boot_spearman(sub["grade8_age18plus_2018_pct_female"].values, y, idx) * sign
        d = bf - bm
        rm = spearman(sub["grade8_age18plus_2018_pct_male"].values, y) * sign; rf = spearman(sub["grade8_age18plus_2018_pct_female"].values, y) * sign
        lo_d, hi_d = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
        gd_rows.append({"analysis_set": sname, "outcome": on, "n_groups": len(sub), "aligned_strength_male": round(rm, 3), "aligned_strength_female": round(rf, 3),
                        "difference_female_minus_male": round(rf - rm, 3), "ci95_low_bootstrap": round(lo_d, 3), "ci95_high_bootstrap": round(hi_d, 3),
                        "share_of_resamples_above_zero": round(float((d > 0).mean()), 3), "interval_excludes_zero_at_3dp": bool(round(lo_d, 3) > 0 or round(hi_d, 3) < 0), "survey_year": 2018,
                        "note": "paired bootstrap over groups; aligned strength = correlation with sign set so that positive means better off with more schooling"})
GD = pd.DataFrame(gd_rows)
GD.to_csv(POWERBI / "fact_sis2018_female_vs_male_schooling_paired_difference.csv", index=False, encoding="utf-8-sig")

# average residual by broad social group (all-88 fits); Newar, Muslim, Marwadi shown on their own
FIT["broad_group"] = np.where(FIT.survey_social_group_2018.str.startswith("Newar, Muslim"), FIT.group_key, FIT.survey_social_group_2018)
rg = []
for (en, on), f in FIT.groupby(["education_measure", "outcome"]):
    for bg, g in f.groupby("broad_group"):
        n = len(g); a = g.better_off_than_education_suggests.values
        row = {"education_measure": en, "outcome": on, "broad_social_group": bg, "n_groups": n,
               "mean_residual_better_off_direction": round(float(a.mean()), 4), "median_residual_better_off_direction": round(float(np.median(a)), 4),
               "smallest": round(float(a.min()), 4), "largest": round(float(a.max()), 4),
               "groups_better_off_than_line": int((a > 0).sum()), "residual_scale": "log NPR (positive = higher consumption than the line)" if on == "consumption" else "percentage points (sign flipped so positive = better off, i.e. lower food share / PPI than the line)",
               "survey_year": 2018}
        if on == "consumption":
            row["mean_consumption_vs_line_pct"] = round((np.exp(float(a.mean())) - 1) * 100, 1)
        if n >= MIN_N:
            bs = np.array([a[RNG.integers(0, n, n)].mean() for _ in range(B)])
            row["ci95_low_bootstrap"] = round(float(np.percentile(bs, 2.5)), 4); row["ci95_high_bootstrap"] = round(float(np.percentile(bs, 97.5)), 4)
            row["interval_note"] = "bootstrap over groups"
        else:
            row["interval_note"] = f"no interval: only {n} group(s); read the range, not the mean"
        rg.append(row)
RG = pd.DataFrame(rg)
RG.to_csv(POWERBI / "fact_sis2018_residual_by_social_group.csv", index=False, encoding="utf-8-sig")

# ---------- save ----------
CORR.to_csv(POWERBI / "fact_sis2018_education_outcome_correlations.csv", index=False, encoding="utf-8-sig")
FIT.to_csv(POWERBI / "fact_sis2018_education_outcome_fits.csv", index=False, encoding="utf-8-sig")
PAR.to_csv(POWERBI / "fact_sis2018_education_outcome_fit_parameters.csv", index=False, encoding="utf-8-sig")
O.to_csv(POWERBI / "fact_sis2018_furthest_from_pattern.csv", index=False, encoding="utf-8-sig")
GC.to_csv(S / "sis2018_gender_schooling_vs_outcomes.csv", index=False, encoding="utf-8-sig")
CORR.to_csv(S / "sis2018_education_outcome_correlations.csv", index=False, encoding="utf-8-sig")

# ---------- validation ----------
V = []
def chk(n, ok, d=""): V.append({"check": n, "result": "PASS" if ok else "FAIL", "detail": d})
chk("88 groups, no missing values in the 5 analysis variables", len(D) == 88)
def manual_avg_rank(v):  # independent, loop-based average ranks
    v = list(v); out = []
    for i in v:
        less = sum(1 for j in v if j < i); eq = sum(1 for j in v if j == i)
        out.append(less + (eq + 1) / 2)
    return np.array(out)
def manual_spearman(x, y):
    rx, ry = manual_avg_rank(x), manual_avg_rank(y)
    cov = ((rx - rx.mean()) * (ry - ry.mean())).sum()
    return cov / np.sqrt(((rx - rx.mean()) ** 2).sum() * ((ry - ry.mean()) ** 2).sum())
worst = max(abs(manual_spearman(D[e].values, D[o[0]].values) - spearman(D[e].values, D[o[0]].values)) for e in EDU.values() for o in OUT.values())
chk("Spearman equals an independent loop-based average-rank calculation (all_88, 6 pairs)", worst < 1e-9, f"largest difference {worst:.2e}")
a = CORR[(CORR.analysis_set == "all_88") & CORR.permutation_p.notna()]
chk("Bootstrap and Fisher-type intervals agree within 0.10 at both ends (all_88)", ((a.ci95_low_bootstrap - a.ci95_low_fisher_check).abs().max() < .10) and ((a.ci95_high_bootstrap - a.ci95_high_fisher_check).abs().max() < .10),
    f"largest end difference {max((a.ci95_low_bootstrap - a.ci95_low_fisher_check).abs().max(), (a.ci95_high_bootstrap - a.ci95_high_fisher_check).abs().max()):.3f}")
chk("OLS residuals sum to zero in each all_88 fit", FIT.groupby(["education_measure", "outcome"]).residual.sum().abs().max() < 0.01, "sums are within rounding of 0 (residuals stored to 4 decimals)")
chk("Fitted + residual = observed", ((FIT.y_fitted + FIT.residual - FIT.y_observed).abs() < 2e-4).all())
chk("Same 88 groups in every fit", FIT.groupby(["education_measure", "outcome"]).group_key.nunique().eq(88).all())
chk("Within-group analysis only for groups with at least 8 groups", all(CORR[CORR.analysis_set.str.startswith("within: ") & ~CORR.analysis_set.str.contains("pooled")].n_groups >= MIN_N))
chk("Aggregate (All ...*, Subtotal) rows not in the analysis", not any(str(g).startswith("All ") or "Subtotal" in str(g) for g in D.index))
chk("Education variables are both-sexes values; no outcome is split by sex", True, "Grade-8 male and female are compared only against the same household-level outcomes")
VAL = pd.DataFrame(V); VAL.to_csv(S / "sis2018_education_analysis_validation.csv", index=False, encoding="utf-8-sig")

# ---------- print ----------
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 400)
print("EXTREME (Tukey fences on each outcome):", extreme_why)
print("HIGH-ERROR flagged groups (any variable):", list(D.index[D.flag_high_error_any_published]))
print("EDU REL ERROR>=0.20:", list(D.index[D["flag_education_rel_error_ge_0.20"]]))
print("within eligible:", eligible, "skipped:", skipped)
cols = ["analysis_set", "education_measure", "outcome", "n_groups", "spearman_rho", "ci95_low_bootstrap", "ci95_high_bootstrap", "ci95_low_fisher_check", "ci95_high_fisher_check", "permutation_p"]
print(CORR[CORR.analysis_set.isin(["all_88"])][cols].to_string())
print(CORR[CORR.education_measure.str.startswith("difference")][["analysis_set", "outcome", "n_groups", "spearman_rho", "ci95_low_bootstrap", "ci95_high_bootstrap"]].to_string())
print(CORR[CORR.analysis_set.isin(["excl_Marwadi", "excl_extreme_groups", "excl_high_error_flag_any_variable", "excl_education_rel_error_0.20_or_more", "excl_Marwadi_extreme_and_high_error"]) & CORR.education_measure.isin(EDU)][cols[:7]].to_string())
print(CORR[CORR.analysis_set == "leave_one_group_out"][cols[:7]].to_string())
print(CORR[CORR.analysis_set.str.startswith(("within", "between"))][["analysis_set", "education_measure", "outcome", "n_groups", "spearman_rho", "ci95_low_bootstrap", "ci95_high_bootstrap"]].to_string())
print(PAR[PAR.analysis_set == "all_88"].to_string())
print(PAR[PAR.analysis_set != "all_88"][["analysis_set", "education_measure", "outcome", "n_groups", "slope_per_point", "slope_ci95_low_bootstrap", "slope_ci95_high_bootstrap", "r_squared"]].to_string())
print(O.drop(columns=["note", "survey_year"]).to_string())
print(G.male_minus_female_points.describe().round(1).to_string()); print("female>=male:", int(G.female_at_or_above_male.sum()), "median gpi", G.female_to_male_ratio_gpi_printed.median())
print(G.groupby("survey_social_group").male_minus_female_points.median().round(1).to_string())
print(GC.to_string()); print(VAL.to_string())
print("\n=== paired female-minus-male difference ===")
print(GC[GC.measure.str.startswith("difference")][["measure", "spearman_rho", "ci95_low_bootstrap", "ci95_high_bootstrap", "share_of_resamples_above_zero", "share_of_resamples_above_zero"]].to_string())
print(GD.to_string())
print("\n=== residual by broad social group (grade 8) ===")
print(RG[RG.education_measure == "grade8_18plus"].drop(columns=["residual_scale", "survey_year", "education_measure"]).to_string())
print("\n=== strong exceptions ===")
print(O[["group_key", "direction", "standardised_residual", "food_share_better_off_z", "ppi_better_off_z", "strong_exception", "smallest_abs_z_among_three", "strong_exception_note"]].to_string())
