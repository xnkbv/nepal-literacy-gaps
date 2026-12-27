"""Part 2, survey steps 3-5: match the 88 survey groups to census groups / Phase 1 clusters / NSO's 8 categories,
attach sample-size and published sampling-error information, add Census 2021 literacy as a cross-check column,
and write Power BI files. No charts.

Rules kept: nothing is estimated or filled in; male/female kept apart where the survey splits them; household-level
measures are labelled and have no male/female split; 2018 (survey) and 2021 (census) are in column names; the survey's
literacy (age 6+) and the census literacy (age 5+) are never combined into one rate.
Match decisions below are mine (name comparison), not an official concordance. Each carries a confidence level.
"""
import pandas as pd
from common import PROCESSED, POWERBI, P1_PROCESSED

S = PROCESSED / "sis2018"
POWERBI.mkdir(parents=True, exist_ok=True)

# survey group_key -> (census names, confidence, note)
H, M, N = "high", "medium", "none"
MAP = {
 "Brahmin (HB)": (["Brahman - Hill"], H, ""),
 "Chhetri (HC)": (["Kshetri"], H, "Census 'Kshetri' is the broad Khas umbrella; the survey's 'Chhetri' is assumed to be the same population."),
 "Thakuri (HC)": (["Thakuri"], H, ""),
 "Sanyasi (HC)": (["Sanyasi/Dasnami"], H, "Census and survey place this group with the Hill high castes; the survey code is HC."),
 "Kayastha (MBC)": (["Kayastha"], H, ""),
 "Rajput (MBC)": (["Rajput"], H, ""),
 "Brahmin (MBC)": (["Brahman - Tarai"], H, ""),
 "Baniya (MOC)": (["Baniyan"], H, "Spelling variant."),
 "Kalwar (MOC)": (["Kalwar"], H, "Census also has a separate small 'Kalar' group (Madhesi Dalit cluster); not used here."),
 "Sudhi (MOC)": (["Sundi"], M, "Spelling differs (Sudhi / Sundi); same position in the Madhesi other-caste list. Not verified against a published concordance."),
 "Yadav (MOC)": (["Yadav"], H, ""), "Mali (MOC)": (["Mali"], H, ""), "Teli (MOC)": (["Teli"], H, ""),
 "Haluwai (MOC)": (["Haluwai"], H, ""), "Sonar (MOC)": (["Sonar"], H, ""),
 "Bhediyar/Gaderi (MOC)": (["Gaderi/Bhediyar"], H, ""), "Kanu (MOC)": (["Kanu"], H, ""),
 "Kurmi (MOC)": (["Kurmi"], H, ""), "Kumhar (MOC)": (["Kumhar"], H, ""), "Barae (MOC)": (["Baraee"], H, "Spelling variant."),
 "Badhae/Kamar (MOC)": (["Badhaee/Badhee", "Kamar"], M, "Survey prints one group 'Badhae/Kamar'; census has two groups. Census values are summed (Kamar is small: 2,318 aged 5+). Whether the survey merges both is not stated."),
 "Hajam/Thakur (MOC)": (["Hajam/Thakur"], H, ""), "Koiri (MOC)": (["Koiri/Kushwaha"], H, ""),
 "Lohar (MOC)": (["Lohar"], H, ""), "Kewat (MOC)": (["Kewat"], H, ""), "Rajbhar (MOC)": (["Rajbhar"], H, ""),
 "Bing/Binda (MOC)": (["Bin"], H, "Census uses 'Bin'."), "Nuniya (MOC)": (["Nuniya"], H, ""),
 "Mallah (MOC)": (["Mallaha"], H, "Spelling variant."), "Kahar (MOC)": (["Kahar"], H, ""), "Lodha (MOC)": (["Lodh"], H, "Spelling variant."),
 "Marwadi": (["Marwadi"], H, ""),
 "Gaine (HD)": (["Gaine"], H, ""), "Badi (HD)": (["Badi"], H, ""),
 "Damai/Dholi (HD)": (["Pariyar"], M, "Census uses 'Pariyar' for the Damai/Dholi/Sunaha group. Alias, not a published concordance."),
 "Kami (HD)": (["Bishwokarma"], M, "Census uses 'Bishwokarma' for the Kami group. Alias; the census category may also hold related blacksmith names."),
 "Sarki (HD)": (["Mijar"], M, "Census uses 'Mijar' for the Sarki group. Alias, not a published concordance."),
 "Musahar (MD)": (["Musahar"], H, ""), "Dom (MD)": (["Dom"], H, ""), "Halkhor (MD)": (["Halkhor"], H, ""),
 "Tatma (MD)": (["Tatma/Tatwa"], H, ""), "Khatwe (MD)": (["Khatwe"], H, ""),
 "Dusadh/Paswan/Pasi (MD)": (["Dusadh/Pasawan/Pasi"], H, "Spelling variant."), "Chamar/Harijan/Ram (MD)": (["Chamar/Harijan/Ram"], H, ""),
 "Dhobi (MD)": (["Dhobi"], H, ""), "Bantar (MD)": (["Bantar/Sardar"], H, ""),
 "Chepang (M/HJ)": (["Chepang/Praja"], H, ""), "Majhi (M/HJ)": (["Majhi"], H, ""), "Tamang (M/HJ)": (["Tamang"], H, ""),
 "Gharti/Bhujel (M/HJ)": (["Gharti/Bhujel"], H, ""), "Gurung (M/HJ)": (["Gurung"], H, ""), "Magar (M/HJ)": (["Magar"], H, ""),
 "Rai (M/HJ)": (["Rai"], H, ""), "Limbu (M/HJ)": (["Yakthung/Limbu"], H, ""), "Sherpa (M/HJ)": (["Sherpa"], H, ""),
 "Kumal (M/HJ)": (["Kumal"], H, ""),
 "Bhote/Walung (M/HJ)": (["Bhote", "Walung"], M, "Survey prints one group 'Bhote/Walung'; census has two groups. Census values are summed (Walung is small: 458 aged 5+)."),
 "Sunuwar (M/HJ)": (["Sunuwar"], H, ""), "Thami (M/HJ)": (["Thami"], H, ""),
 "Danuwar (M/HJ)": (["Danuwar"], H, "Name match is clear. But the survey tags Danuwar as Mountain/Hill Janajati while the Part 2 NSO crosswalk (inferred from NSO counts) puts it with Tarai Janajatis."),
 "Hayu (M/HJ)": (["Hayu"], H, ""), "Darai (M/HJ)": (["Darai"], H, ""), "Pahari (M/HJ)": (["Pahari"], H, ""), "Bote (M/HJ)": (["Bote"], H, ""),
 "Dura (M/HJ)": (["Dura"], H, ""), "Byasi (M/HJ)": (["Byasi/Sauka"], H, ""), "Baramu (M/HJ)": (["Baram / Baramu"], H, ""),
 "Raji (M/HJ)": (["Raji"], H, ""), "Chhantyal (M/HJ)": (["Chhantyal/Chhantel"], H, ""), "Jirel (M/HJ)": (["Jirel"], H, ""),
 "Lepcha (M/HJ)": (["Lepcha"], H, ""), "Thakali (M/HJ)": (["Thakali"], H, ""), "Yakha (M/HJ)": (["Yakkha"], H, "Spelling variant."),
 "Yholmo (M/HJ)": (["Hyolmo/Yholmopa"], H, ""),
 "Tharu (TJ)": (["Tharu"], M, "Census also lists 'Ranatharu' (77,394 aged 5+) separately. Whether the survey's Tharu includes Rana Tharu is not stated, so it is left out."),
 "Dhanuk (TJ)": (["Dhanuk"], H, "Survey Box 3.1 and the census crosswalk both treat Dhanuk as Tarai Janajati."),
 "Rajbansi (TJ)": (["Rajbansi"], H, ""), "Tajpuriya (TJ)": (["Tajpuriya"], H, ""), "Dhimal (TJ)": (["Dhimal"], H, ""),
 "Gangai (TJ)": (["Gangai"], H, ""), "Meche (TJ)": (["Meche"], H, ""), "Koche (TJ)": (["Koche"], H, ""),
 "Jhangad (TJ)": ([], N, "No census group of this name in Census 2021 Table 102 as used in Part 1. Possible alias of 'Oraon/Kudukh' (not verified), so no census value is attached."),
 "Santhal (TJ)": (["Santhal"], H, ""), "Munda/Mudiyari (TJ)": (["Munda"], H, ""), "Kisan (TJ)": (["Kisan"], H, ""),
 "Newar": (["Newa (Newar)"], H, ""), "Muslim": (["Musalman"], H, "Census 'Musalman' is a religion-based group; the survey's Muslim is one group of 200 households across all Muslim communities."),
}
CODE_TO_SOCIAL = {"HB": "Hill Brahmin", "HC": "Hill Chhetri", "MBC": "Madhesi Brahmin/Chhetri (B/C)", "MOC": "Madhesi Other Castes (OC)",
                  "HD": "Hill Dalit", "MD": "Madhesi Dalit", "M/HJ": "Mountain/Hill Janajati", "TJ": "Tarai Janajati", "": "Newar, Muslim or Marwadi (no code)"}
# survey social group -> Phase 1 cluster it should correspond to
CODE_TO_CLUSTER = {"HB": "Hill Brahmin", "HC": "Hill Chhetri", "MBC": "Madhesi Brahmin/Rajput", "MOC": "Madhesi other castes", "HD": "Hill Dalit",
                    "MD": "Madhesi Dalit", "M/HJ": "Mountain/Hill Janajati", "TJ": "Tarai Janajati"}
CODE_TO_NSO = {"HB": "Hill Castes", "HC": "Hill Castes", "MBC": "Madhesh/Tarai Castes", "MOC": "Madhesh/Tarai Castes", "HD": "Hill Dalits",
               "MD": "Madhesh/Tarai Dalits", "M/HJ": "Mountain/Hill Janajatis", "TJ": "Tarai Janajatis"}

# --- load survey tables -------------------------------------------------------------
def rd(t):
    return pd.read_csv(S / f"sis2018_annex_{t}.csv", keep_default_na=False, na_values=[""]).assign()
t42, t44, t56, t57, t58, t510, t511, t512, t517, t518, t519, t520 = (rd(x) for x in ["4_2", "4_4", "5_6", "5_7", "5_8", "5_10", "5_11", "5_12", "5_17A", "5_18", "5_19", "5_20"])
groups = t42[["group_key", "group_name", "survey_code"]].copy()
groups["survey_code"] = groups.survey_code.fillna("")
for _d in (t42, t44, t56, t57, t58, t510, t511, t512, t517, t518, t519, t520):
    _d["survey_code"] = _d.survey_code.fillna("")
assert set(MAP) == set(groups.group_key), (set(MAP) ^ set(groups.group_key))

# --- census side --------------------------------------------------------------------
lit = pd.read_csv(P1_PROCESSED / "literacy_group.csv")
cw = pd.read_csv(PROCESSED / "caste_crosswalk.csv").set_index("caste_group")
allcensus = set(lit.caste_group)
for k, (names, *_rest) in MAP.items():
    for n in names:
        assert n in allcensus, (k, n)

rows = []
for _, g in groups.iterrows():
    names, conf, note = MAP[g.group_key]
    code = g.survey_code
    rec = {"group_key": g.group_key, "group_name": g.group_name, "survey_code": code,
           "survey_social_group_2018": CODE_TO_SOCIAL[code],
           "census_group_names_matched": " + ".join(names), "n_census_groups_matched": len(names),
           "crosswalk_confidence": conf, "crosswalk_note": note}
    if names:
        clusters = sorted({cw.loc[n, "phase1_cluster"] for n in names})
        cats = sorted({cw.loc[n, "nso_category"] for n in names})
        rec["phase1_cluster"] = " / ".join(clusters)
        rec["nso_category_crosswalk"] = " / ".join(cats)
        sub = lit[lit.caste_group.isin(names)]
        for sex, lab in [("Male", "male"), ("Female", "female"), ("Total", "both")]:
            s = sub[sub.sex == sex]
            rec[f"census2021_pop_age5plus_{lab}"] = int(s.pop_5plus.sum())
            rec[f"census2021_literacy_pct_age5plus_{lab}"] = round(100 * s.literate.sum() / s.pop_5plus.sum(), 2)
    else:
        rec["phase1_cluster"] = rec["nso_category_crosswalk"] = ""
    # consistency of the survey's own grouping with the Phase 1 cluster / NSO category
    flags = []
    if names:
        exp_c = CODE_TO_CLUSTER.get(code)
        if exp_c and rec["phase1_cluster"] != exp_c:
            flags.append(f"survey group ({code}) expects cluster '{exp_c}', crosswalk has '{rec['phase1_cluster']}'")
        exp_n = CODE_TO_NSO.get(code)
        if exp_n and rec["nso_category_crosswalk"] != exp_n:
            flags.append(f"survey group ({code}) expects NSO category '{exp_n}', crosswalk has '{rec['nso_category_crosswalk']}'")
        inferred = [n for n in names if cw.loc[n, "match_type"] != "cluster default"]
        if inferred:
            flags.append("NSO category of this census group was inferred from NSO counts (Part 2 step 1)")
    rec["grouping_flags"] = "; ".join(flags)
    rows.append(rec)
dim = pd.DataFrame(rows)

# --- sample size and published sampling error ----------------------------------------
se = pd.read_csv(S / "sis2018_published_sampling_errors.csv")
ANNEXA = {"Brahman – Hill": "Brahmin (HB)", "Chhetri": "Chhetri (HC)", "Thakuri": "Thakuri (HC)", "Sanyasi/Dashnami": "Sanyasi (HC)",
          "Yadav": "Yadav (MOC)", "Teli": "Teli (MOC)", "Koiri, Kushwaha": "Koiri (MOC)", "Kurmi": "Kurmi (MOC)",
          "Kami": "Kami (HD)", "Damai/Dholi": "Damai/Dholi (HD)", "Sarki": "Sarki (HD)",
          "Chamar/Harijan/Ram": "Chamar/Harijan/Ram (MD)", "Musahar": "Musahar (MD)", "Dusadh/Paswan/Pasi": "Dusadh/Paswan/Pasi (MD)",
          "Magar": "Magar (M/HJ)", "Tamang": "Tamang (M/HJ)", "Rai": "Rai (M/HJ)", "Gurung": "Gurung (M/HJ)", "Limbu": "Limbu (M/HJ)", "Sherpa": "Sherpa (M/HJ)",
          "Tharu": "Tharu (TJ)", "Dhanuk": "Dhanuk (TJ)", "Newar": "Newar", "Muslim": "Muslim"}
se["group_key"] = se.group_name_annexA.map(ANNEXA)
assert se.group_key.notna().all(), se[se.group_key.isna()].group_name_annexA.unique()
for c in ["value_r", "standard_error", "ci95_lower", "ci95_upper"]:
    se[c + "_pct"] = (se[c] * 100).round(2)  # unit change only: fraction -> percent
se.to_csv(S / "sis2018_published_sampling_errors.csv", index=False, encoding="utf-8-sig")  # now with group_key and percent columns
VAR_TO_ANNEX = {"Literacy status": ("4.2", "both_sexes"), "Educational attainment": ("4.4", "both_sexes"), "Landholding status": ("5.6", "pct")}
lit_se = se[se.variable == "Literacy status"].set_index("group_key")
att_se = se[se.variable == "Educational attainment"].set_index("group_key")
land_se = se[se.variable == "Landholding status"].set_index("group_key")
dim["design_households_interviewed"] = 200
dim["design_sample_note"] = "Design: 200 households per group (Annex A, printed p.174). Number of people actually interviewed per group is not published."
dim["published_sampling_error"] = dim.group_key.isin(se.group_key.unique())
def hi(gk):
    s = se[se.group_key == gk]
    return "; ".join(s[s.flag_high_relative_error].variable) if len(s) else ""
dim["published_high_relative_error_vars"] = dim.group_key.map(hi)
dim["literacy_weighted_cases"] = dim.group_key.map(lit_se.weighted_cases)
dim["landholding_weighted_cases"] = dim.group_key.map(land_se.weighted_cases)
dim["sample_flag"] = dim.apply(lambda r: "no published margin of error: only the design assumption (about +/-10 points at 95%, p=0.5, 200 households)" if not r.published_sampling_error
                               else ("published sampling error; some variables have relative error of 0.30 or more" if r.published_high_relative_error_vars else "published sampling error"), axis=1)
dim["small_survey_group_flag"] = ""  # filled below from weighted cases where published
small = dim.landholding_weighted_cases.notna() & (dim.landholding_weighted_cases < 200)
dim.loc[small, "small_survey_group_flag"] = "Annex A weighted household cases under 200 (weights shrink this group; raw n not published)"
dim["survey_year"] = 2018
dim["census_year"] = 2021
dim["census_literacy_base"] = "population aged 5+"

# --- wide analysis table ---------------------------------------------------------------
def pick(df, cols, prefix, rename=None):
    d = df.set_index("group_key")[cols].copy()
    d.columns = [f"{prefix}{c}" for c in cols]
    return d
wide = dim.set_index("group_key")
parts = [
    pick(t42, ["male", "female", "both_sexes"], "literacy_age6plus_2018_pct_"),
    pick(t44, ["male", "female", "both_sexes"], "grade8_age18plus_2018_pct_"),
    pick(t56, ["pct"], "hh_land_owned_2018_pct_"), pick(t57, ["pct"], "hh_women_own_land_2018_pct_"), pick(t58, ["pct"], "hh_sharecropping_2018_pct_"),
    pick(t510, ["agriculture", "non_agriculture", "casual_labour"], "hh_main_occupation_2018_pct_"),
    pick(t511, ["agriculture", "non_agriculture", "casual_labour"], "hh_cash_income_source_2018_pct_"),
    pick(t512, ["pct"], "hh_member_out_migrated_for_work_2018_pct_"),
    pick(t517, ["nsis_2018"], "hh_consumption_per_capita_2018_npr_"),
    pick(t518, ["pct"], "hh_food_over_two_thirds_of_consumption_2018_pct_"), pick(t519, ["pct"], "hh_food_sufficient_from_own_production_2018_pct_"),
    pick(t520, ["ppi_2018"], "hh_poverty_probability_index_2018_pct_"),
]
for p in parts:
    wide = wide.join(p)
wide.columns = [c.replace("_pct_pct", "_pct").replace("pct_pct", "pct").replace("npr_nsis_2018", "npr") for c in wide.columns]
wide = wide.reset_index()
wide.to_csv(PROCESSED / "sis2018_group_analysis_wide.csv", index=False, encoding="utf-8-sig")

# --- Power BI files ---------------------------------------------------------------------
dim.to_csv(POWERBI / "dim_sis2018_group.csv", index=False, encoding="utf-8-sig")
MEAS = [  # (table df, columns, domain, measure label, level, unit, base, annex id, cols->sex)
 (t42, {"male": "Male", "female": "Female", "both_sexes": "Both sexes"}, "Education", "Literate (can read and write)", "individual", "% of persons", "aged 6+", "4.2"),
 (t44, {"male": "Male", "female": "Female", "both_sexes": "Both sexes"}, "Education", "Completed grade 8 or above", "individual", "% of persons", "aged 18+", "4.4"),
 (t56, {"pct": "Household"}, "Land", "Household has land", "household", "% of households", "households", "5.6"),
 (t57, {"pct": "Household"}, "Land", "Household has a woman who owns land", "household", "% of households", "households", "5.7"),
 (t58, {"pct": "Household"}, "Land", "Household sharecropping", "household", "% of households", "households", "5.8"),
 (t510, {"agriculture": "Household", "non_agriculture": "Household", "casual_labour": "Household"}, "Occupation", "Main occupation of household", "household", "% of households", "households", "5.10"),
 (t511, {"agriculture": "Household", "non_agriculture": "Household", "casual_labour": "Household"}, "Occupation", "Major source of cash income", "household", "% of households", "households", "5.11"),
 (t512, {"pct": "Household"}, "Occupation", "Household has a member out-migrated for work", "household", "% of households", "households", "5.12"),
 (t517, {"nsis_2018": "Household"}, "Living standards", "Average annual consumption per person", "household", "NPR per person per year", "persons (per capita)", "5.17A"),
 (t518, {"pct": "Household"}, "Living standards", "Spends over 2/3 of consumption on food", "household", "% of households", "households", "5.18"),
 (t519, {"pct": "Household"}, "Living standards", "Food sufficient all year from own production", "household", "% of households", "households", "5.19"),
 (t520, {"ppi_2018": "Household"}, "Living standards", "Poverty Probability Index (modelled likelihood below $1.25 line)", "household", "% of households", "households", "5.20"),
]
long_rows = []
for df, colmap, domain, label, level, unit, base, ann in MEAS:
    for _, r in df.iterrows():
        for c, sex in colmap.items():
            m = label if len(colmap) == 1 or sex != "Household" else f"{label}: {c.replace('_', ' ')}"
            rec = {"group_key": r.group_key, "survey_year": 2018, "domain": domain, "measure": m, "sex": sex, "level": level,
                   "can_split_by_sex": level == "individual", "value": r[c], "unit": unit, "base": base,
                   "annex_table": ann, "pdf_page": int(r.pdf_page), "printed_page": int(r.printed_page)}
            if ann in ("4.2", "4.4", "5.6") and sex in ("Both sexes", "Household") and r.group_key in se.group_key.values:
                s = {"4.2": lit_se, "4.4": att_se, "5.6": land_se}[ann].loc[r.group_key]
                rec.update({"published_se_points": s.standard_error_pct, "published_ci95_lower": s.ci95_lower_pct, "published_ci95_upper": s.ci95_upper_pct,
                            "published_design_effect": s.design_effect, "published_relative_error": s.relative_error,
                            "published_error_printed_page": int(s.printed_page)})
            if ann == "4.2" and r.group_key == "Limbu (M/HJ)" and sex == "Both sexes":
                rec["measurement_note"] = "Annex 4.2 prints 83.0; Annex A (sampling errors) prints 0.839 for the same group. Annex 4.2 is used (male 91.9, female 74.2 are consistent with 83.0); the Annex A error values are shown as printed."
            if ann == "5.20":
                rec["measurement_note"] = ("Modelled, not measured. The 10-question scorecard includes the male head's job type (Q2) and any farmland/irrigation (Q10); "
                                           "do not use it as an independent outcome when testing links to occupation or land.")
            if ann == "5.19":
                rec["measurement_note"] = "Food from own production is tied to land; do not treat as independent of land measures."
            if ann == "5.17A":
                rec["measurement_note"] = "2018 value only. 2012 values are not used: the annex does not say whether they are inflation-adjusted."
            long_rows.append(rec)
fact = pd.DataFrame(long_rows)
fact.to_csv(POWERBI / "fact_sis2018_outcomes_long.csv", index=False, encoding="utf-8-sig")

# --- census cross-check (separate table, own year and base) ----------------------------
cc = []
for _, r in dim.iterrows():
    for lab, sex in [("male", "Male"), ("female", "Female"), ("both", "Both sexes")]:
        if f"census2021_literacy_pct_age5plus_{lab}" in dim.columns and pd.notna(r.get(f"census2021_literacy_pct_age5plus_{lab}")):
            surv = t42.set_index("group_key").loc[r.group_key, {"male": "male", "female": "female", "both": "both_sexes"}[lab]]
            cc.append({"group_key": r.group_key, "sex": sex, "survey_year": 2018, "survey_literacy_pct_age6plus": surv,
                       "census_year": 2021, "census_literacy_pct_age5plus": r[f"census2021_literacy_pct_age5plus_{lab}"],
                       "census_pop_age5plus": r[f"census2021_pop_age5plus_{lab}"], "crosswalk_confidence": r.crosswalk_confidence,
                       "note": "Different years (2018, 2021) and different age bases (6+, 5+). Cross-check only; not a change over time."})
pd.DataFrame(cc).to_csv(POWERBI / "fact_sis2018_vs_census2021_literacy_crosscheck.csv", index=False, encoding="utf-8-sig")

# --- validation -------------------------------------------------------------------------
V = []
def chk(name, ok, detail=""):
    V.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
for t, d in {"4.2": t42, "4.4": t44, "5.6": t56, "5.7": t57, "5.8": t58, "5.10": t510, "5.11": t511, "5.12": t512, "5.17A": t517, "5.18": t518, "5.19": t519, "5.20": t520}.items():
    miss = sorted(set(groups.group_key) - set(d.group_key))
    chk(f"Annex {t}: 88 groups present", len(d) == 88 and not miss, f"{len(d)} rows; missing: {miss or 'none'}; duplicates: {d.group_key.duplicated().sum()}")
chk("Group codes match Box 3.1 counts", groups.survey_code.value_counts().to_dict() == {"M/HJ": 28, "MOC": 24, "TJ": 12, "MD": 9, "HD": 5, "HC": 3, "MBC": 3, "HB": 1, "": 3},
    str(groups.survey_code.value_counts().to_dict()) + " (Box 3.1: HB1 HC3 MBC3 MOC24 HD5 MD9 M/HJ28 TJ12 + Newar, Muslim, Marwadi)")
chk("5.10 and 5.11 rows sum to 100", (t510[["agriculture", "non_agriculture", "casual_labour"]].sum(axis=1).round(1) == 100).all() and (t511[["agriculture", "non_agriculture", "casual_labour"]].sum(axis=1).round(1) == 100).all())
for t, d in {"4.2": t42, "4.4": t44}.items():
    chk(f"Annex {t}: GPI = female / male (rounded to 2 dp)", ((d.female / d.male).round(2) - d.gpi).abs().max() < 0.011, f"max diff {((d.female / d.male).round(2) - d.gpi).abs().max():.3f}")
    chk(f"Annex {t}: both-sexes value lies between male and female", ((d.both_sexes >= d[['male', 'female']].min(axis=1) - .05) & (d.both_sexes <= d[['male', 'female']].max(axis=1) + .05)).all())
chk("5.17A: % change recomputes from 2012 and 2018 values", (((t517.nsis_2018 / t517.nsis_2012 - 1) * 100) - t517["pct_change"]).abs().max() < 0.1)
lo = (t520.ppi_2018 - .05) / (t520.ppi_2012 + .05) * 100 - 100 - .05; hi_ = (t520.ppi_2018 + .05) / (t520.ppi_2012 - .05) * 100 - 100 + .05
chk("5.20: % change within rounding range of printed 2012 and 2018 values", ((t520["pct_change"] >= lo) & (t520["pct_change"] <= hi_)).all(), "16 rows differ from the unrounded calculation by up to 0.7 points because printed values have one decimal")
# Annex A vs annex tables (Annex A values are 3-decimal fractions; the annex tables have 1 decimal, so small differences are rounding/weights)
diffs = []
for _, r in se.iterrows():
    if r.variable in VAR_TO_ANNEX:
        a, col = VAR_TO_ANNEX[r.variable]
        printed = {"4.2": t42, "4.4": t44, "5.6": t56}[a].set_index("group_key").loc[r.group_key, col]
        diffs.append((r.group_key, r.variable, printed, round(r.value_r * 100, 1), round(printed - r.value_r * 100, 2)))
dd = pd.DataFrame(diffs, columns=["group_key", "variable", "annex_table_value", "annexA_value", "diff"])
out = dd[dd["diff"].abs() > 0.35]
V.append({"check": "Annex A published values vs annex-table values for the same group (literacy, grade 8, land; 72 comparisons)",
          "result": "PASS" if out.empty else "FLAG",
          "detail": f"{(dd['diff'].abs() <= 0.35).sum()} of 72 within 0.35 points (largest of these {dd[dd['diff'].abs() <= 0.35]['diff'].abs().max():.2f}); outside: " +
                    ("none" if out.empty else "; ".join(f"{r.group_key} {r.variable}: annex table {r.annex_table_value} vs Annex A {r.annexA_value}" for r in out.itertuples()))})
fact_note = {(r.group_key, r.variable) for r in out.itertuples()}
chk("Annex A: 24 groups x 7 variables", len(se) == 168 and se.group_key.nunique() == 24)
agg = pd.read_csv(S / "sis2018_aggregate_rows.csv")
chk("Aggregate rows (All ...*, Subtotal) kept out of the 88-group tables", not any(str(k).startswith("All ") or "Subtotal" in str(k) for k in groups.group_key) and len(agg) == 22, f"{len(agg)} aggregate rows in sis2018_aggregate_rows.csv")
chk("No group counted twice in the long fact table", not fact.duplicated(["group_key", "annex_table", "measure", "sex"]).any())
chk("Every group has all 12 tables", fact.groupby("group_key").annex_table.nunique().eq(12).all())
matched = dim[dim.n_census_groups_matched > 0]
chk("Census match: all matched names exist in Census 2021 group list", True, f"{len(matched)} of 88 survey groups matched; unmatched: {', '.join(dim[dim.n_census_groups_matched == 0].group_key)}")
chk("Census match confidence counts", True, str(dim.crosswalk_confidence.value_counts().to_dict()))
c2 = pd.DataFrame(cc); c2 = c2[c2.sex == "Both sexes"]
rho = c2.survey_literacy_pct_age6plus.rank().corr(c2.census_literacy_pct_age5plus.rank())
chk("Cross-check: rank correlation of survey (2018, 6+) and census (2021, 5+) literacy, both sexes", True,
    f"Spearman rho {rho:.2f} over {len(c2)} groups. Description of agreement only; ages and years differ.")
pd.DataFrame(V).to_csv(S / "sis2018_validation_checks.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(V).to_string())
print("\nGrouping flags:"); print(dim[dim.grouping_flags != ""][["group_key", "grouping_flags"]].to_string())
print("\nSurvey literacy minus census (both sexes), points, largest 6:")
c2["gap"] = c2.survey_literacy_pct_age6plus - c2.census_literacy_pct_age5plus
print(c2.reindex(c2.gap.abs().sort_values(ascending=False).index).head(6)[["group_key", "survey_literacy_pct_age6plus", "census_literacy_pct_age5plus", "gap"]].to_string())
print("median gap", c2.gap.median().round(1))
