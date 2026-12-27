"""Step 2 - map Phase 1's 142 census groups (and 11 clusters) to NSO's 8 broad caste categories, then test the mapping.

Why derived, not looked up: the NSO report (section 1.4.1) names the 8 categories but
does not list which census groups belong to each. NSO's census Table 102 (already in
Part 1) gives the people aged 5+ in each of the 8 categories for Nepal and every
district. A group's category is therefore found by making group counts add up to
those published counts:
  - national totals must match exactly (hard constraint)
  - the 77 district totals must match as closely as possible (soft; small differences
    are expected because NSO folds tiny district counts into "Others")
  - ties are broken toward the Phase 1 cluster's default category
Everything Phase 1 holds is read-only here.

Writes to data/processed/:
  caste_crosswalk.csv             142 groups -> NSO category, with flags
  cluster_category_split.csv      which clusters split across categories
  crosswalk_test_counts.csv       Phase 1 counts added up vs NSO Table 102 (national + province)
  crosswalk_test_rates.csv        Phase 1 literacy rates added up vs report Table 5.2 (5+, by sex)
"""
import pandas as pd
import pulp

from common import P1_PROCESSED, PROCESSED, NSO_CATEGORIES, T102_TO_NSO

CATS = list(NSO_CATEGORIES)
CLUSTER_DEFAULT = {
    "Hill Brahmin": "Hill Castes", "Hill Chhetri": "Hill Castes",
    "Madhesi Brahmin/Rajput": "Madhesh/Tarai Castes", "Madhesi other castes": "Madhesh/Tarai Castes",
    "Hill Dalit": "Hill Dalits", "Madhesi Dalit": "Madhesh/Tarai Dalits",
    "Newar": "Mountain/Hill Janajatis", "Mountain/Hill Janajati": "Mountain/Hill Janajatis",
    "Tarai Janajati": "Tarai Janajatis", "Muslim": "Religious/Linguistic groups",
    "Others": "Others, Foreigners & Not Stated",
}


def read_t102() -> pd.DataFrame:
    """Part 1's flat copy of census Table 102 -> rows of (level, area, category, total)."""
    t = pd.read_csv(P1_PROCESSED / "extracted" / "Literacy_Status_Cast_Ethnicity_NPHC_2021.csv")
    rows, level, area = [], "Nepal", "Nepal"
    for _, r in t.iterrows():
        if pd.isna(r["Caste/Ethnicity"]):
            if pd.notna(r["Area"]): level, area = "Nepal", "Nepal"
            elif pd.notna(r["Area_2"]): level, area = "province", str(r["Area_2"]).strip()
            elif pd.notna(r["Area_3"]): level, area = "district", str(r["Area_3"]).strip()
            elif pd.notna(r["Area_4"]): level, area = "local", str(r["Area_4"]).strip()
        elif str(r["Caste/Ethnicity"]).strip() != "All Caste":
            cat = T102_TO_NSO[str(r["Caste/Ethnicity"]).strip()]
            rows.append((level, area, cat, float(r["Total"])))
    return pd.DataFrame(rows, columns=["level", "area", "category", "pop_5plus_nso"])


def load_phase1():
    group = pd.read_csv(P1_PROCESSED / "literacy_group.csv", encoding="utf-8-sig")
    gd = pd.read_csv(P1_PROCESSED / "literacy_group_district.csv", encoding="utf-8-sig")
    lk = pd.read_csv(P1_PROCESSED / "district_lookup.csv", encoding="utf-8-sig")
    lk["area_key"] = lk["district_census_name"].str.strip().str.lower()
    gd["area_key"] = gd["district_code"].map(dict(zip(lk.district_code, lk.area_key)))
    return group, gd, lk


def derive(group_total, gd_total, t102):
    groups = list(group_total.index)
    prior = {g: CLUSTER_DEFAULT[group_total.loc[g, "cluster"]] for g in groups}
    nat = t102[t102.level == "Nepal"].set_index("category")["pop_5plus_nso"]
    dist = t102[t102.level == "district"].copy()
    dist["area_key"] = dist["area"].str.lower()
    dist_t = dist.set_index(["area_key", "category"])["pop_5plus_nso"]
    pop = gd_total.groupby(["area_key", "caste_group"])["pop_5plus"].sum()

    m = pulp.LpProblem("crosswalk", pulp.LpMinimize)
    x = {(g, c): pulp.LpVariable(f"x_{i}_{j}", cat="Binary")
         for i, g in enumerate(groups) for j, c in enumerate(CATS)}
    for g in groups:
        m += pulp.lpSum(x[g, c] for c in CATS) == 1
    for c in CATS:
        m += pulp.lpSum(x[g, c] * int(group_total.loc[g, "pop_5plus"]) for g in groups) == int(nat[c])
    slack = []
    for d in sorted(set(dist.area_key)):
        sub = pop.loc[d]
        for j, c in enumerate(CATS):
            target = float(dist_t.get((d, c), 0.0))
            sp = pulp.LpVariable(f"p_{len(slack)}", 0)
            sn = pulp.LpVariable(f"n_{len(slack)}", 0)
            m += pulp.lpSum(x[g, c] * float(v) for g, v in sub.items()) - target == sp - sn
            slack += [sp, sn]
    m += pulp.lpSum(slack) + 0.001 * pulp.lpSum(x[g, c] for g in groups for c in CATS if c != prior[g])
    m.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=180))
    assert pulp.LpStatus[m.status] == "Optimal", pulp.LpStatus[m.status]
    sol = {g: next(c for c in CATS if x[g, c].value() > 0.5) for g in groups}
    return sol, prior, sum(v.value() for v in slack)


def main():
    group, gd, lk = load_phase1()
    gtot = group[group.sex == "Total"].set_index("caste_group")
    gdtot = gd[gd.sex == "Total"]
    t102 = read_t102()

    sol, prior, residual = derive(gtot, gdtot, t102)
    print(f"Solver: district-level residual across 77 districts x 8 categories = {residual:,.0f} people "
          f"(of {int(gtot.pop_5plus.sum()):,})")

    # ---------- crosswalk table ----------
    rows = []
    for g in gtot.index:
        moved = sol[g] != prior[g]
        n = int(gtot.loc[g, "pop_5plus"])
        if moved:
            mtype = "moved from cluster default"
            note = (f"Cluster default is {prior[g]}, but NSO's Table 102 counts only add up with this group in "
                    f"{sol[g]}. Inferred from counts, not from a published NSO member list.")
        else:
            mtype, note = "cluster default", ""
        flag = ""
        if moved and n >= 10_000:
            flag = "CHECK: inferred, large group"
        elif moved:
            flag = "inferred, small group (<10,000)"
        elif n < 500:
            flag = "tiny group: category cannot be tested against NSO counts"
        rows.append({"caste_group": g, "phase1_cluster": gtot.loc[g, "cluster"], "nso_category": sol[g],
                     "pop_5plus": n, "match_type": mtype, "flag": flag, "note": note})
    cw = pd.DataFrame(rows).sort_values(["nso_category", "phase1_cluster", "pop_5plus"], ascending=[True, True, False])
    cw.to_csv(PROCESSED / "caste_crosswalk.csv", index=False, encoding="utf-8-sig")

    # ---------- clusters that split ----------
    sp = cw.groupby(["phase1_cluster", "nso_category"]).agg(groups=("caste_group", "count"), pop_5plus=("pop_5plus", "sum")).reset_index()
    sp["share_of_cluster_pct"] = 100 * sp.pop_5plus / sp.groupby("phase1_cluster").pop_5plus.transform("sum")
    sp["cluster_splits"] = sp.groupby("phase1_cluster").nso_category.transform("nunique") > 1
    sp.to_csv(PROCESSED / "cluster_category_split.csv", index=False, encoding="utf-8-sig")

    # ---------- test 1: counts vs Table 102 ----------
    cwmap = dict(zip(cw.caste_group, cw.nso_category))
    naive = {g: prior[g] for g in gtot.index}
    out = []
    nat = t102[t102.level == "Nepal"].set_index("category")["pop_5plus_nso"]
    for label, mp in [("crosswalk", cwmap), ("cluster default only", naive)]:
        agg = gtot.assign(cat=gtot.index.map(mp)).groupby("cat").pop_5plus.sum()
        for c in CATS:
            out.append({"mapping": label, "category": c, "phase1_pop_5plus": int(agg.get(c, 0)),
                        "nso_t102_pop_5plus": int(nat[c]), "difference": int(agg.get(c, 0) - nat[c])})
    counts = pd.DataFrame(out)
    counts.to_csv(PROCESSED / "crosswalk_test_counts.csv", index=False, encoding="utf-8-sig")

    # ---------- test 2: rates vs Table 5.2 (overall, 5+) ----------
    t52 = pd.read_csv(PROCESSED / "nso_t5_2_literacy_by_age.csv")
    pub = t52[(t52.age_band == "Overall") & (t52.category != "Total")][["category", "sex", "literacy_rate"]]
    pub = pub.rename(columns={"literacy_rate": "nso_report_rate_5plus"})
    res = []
    for label, mp in [("crosswalk", cwmap), ("cluster default only", naive)]:
        g2 = group.assign(cat=group.caste_group.map(mp))
        s = g2.groupby(["cat", "sex"])[["pop_5plus", "literate"]].sum().reset_index()
        s["phase1_rate_5plus"] = 100 * s.literate / s.pop_5plus
        s["sex"] = s.sex.replace({"Total": "Both"})
        r = pub.merge(s, left_on=["category", "sex"], right_on=["cat", "sex"], how="left")
        r["mapping"] = label
        r["difference_points"] = r.phase1_rate_5plus - r.nso_report_rate_5plus
        res.append(r[["mapping", "category", "sex", "pop_5plus", "literate", "phase1_rate_5plus",
                      "nso_report_rate_5plus", "difference_points"]])
    rates = pd.concat(res)
    rates.to_csv(PROCESSED / "crosswalk_test_rates.csv", index=False, encoding="utf-8-sig")

    # ---------- print for review ----------
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 60)
    print("\nGROUPS MOVED FROM THEIR CLUSTER'S DEFAULT CATEGORY")
    print(cw[cw.match_type != "cluster default"][["caste_group", "phase1_cluster", "nso_category", "pop_5plus", "flag"]].to_string(index=False))
    print("\nCLUSTERS SPLIT ACROSS CATEGORIES")
    print(sp[sp.cluster_splits][["phase1_cluster", "nso_category", "groups", "pop_5plus", "share_of_cluster_pct"]].round(1).to_string(index=False))
    print("\nTEST 1 - counts aged 5+ vs NSO Table 102 (difference = Phase 1 minus NSO)")
    print(counts.pivot(index="category", columns="mapping", values="difference").to_string())
    print("\nTEST 2 - literacy rate, 5+, crosswalk: Phase 1 vs report Table 5.2 (points)")
    r = rates[rates.mapping == "crosswalk"].pivot(index="category", columns="sex", values="difference_points").round(3)
    print(r.to_string())
    print("max |difference|, crosswalk:", rates[rates.mapping == "crosswalk"].difference_points.abs().max().round(3),
          "| cluster default only:", rates[rates.mapping != "crosswalk"].difference_points.abs().max().round(3))


if __name__ == "__main__":
    main()
