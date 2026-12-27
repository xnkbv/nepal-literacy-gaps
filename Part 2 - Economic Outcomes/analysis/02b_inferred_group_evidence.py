"""Step 2b - evidence for each group whose NSO category differs from its Phase 1 cluster's default.

For every such group this asks: what happens to the fit if ONLY that group is put back in its
cluster's default category (all other groups unchanged)?
  * district misfit  = people in the two affected categories that do not match NSO's census
                       Table 102 district totals, summed over 77 districts
  * national misfit  = people by which the two national totals would be wrong
  * rate check       = largest difference (points) between Phase 1's literacy rates and the report's
                       Table 5.2 (5+, male, female, both) for the two affected categories

Placement itself used POPULATION COUNTS ONLY (Table 102 national and district totals).
Literacy rates were NOT used to place any group; they are used here, afterwards, as an independent check.

Writes data/processed/inferred_group_evidence.csv
"""
import importlib

import pandas as pd

from common import PROCESSED, NSO_CATEGORIES

cw_mod = importlib.import_module("02_crosswalk")
CATS = list(NSO_CATEGORIES)


def main():
    group, gd, lk = cw_mod.load_phase1()
    gtot = group[group.sex == "Total"].set_index("caste_group")
    gdtot = gd[gd.sex == "Total"]
    t102 = cw_mod.read_t102()
    cw = pd.read_csv(PROCESSED / "caste_crosswalk.csv")
    t52 = pd.read_csv(PROCESSED / "nso_t5_2_literacy_by_age.csv")
    pub = t52[(t52.age_band == "Overall") & (t52.category != "Total")].set_index(["category", "sex"]).literacy_rate

    assign = dict(zip(cw.caste_group, cw.nso_category))
    default = {g: cw_mod.CLUSTER_DEFAULT[gtot.loc[g, "cluster"]] for g in gtot.index}

    dist = t102[t102.level == "district"].copy()
    dist["area_key"] = dist.area.str.lower()
    target = dist.set_index(["area_key", "category"]).pop_5plus_nso
    keys = sorted(set(dist.area_key))
    pop = gdtot.groupby(["area_key", "caste_group"]).pop_5plus.sum().unstack(fill_value=0)   # district x group
    pop = pop.reindex(keys, fill_value=0)

    def district_misfit(mapping, cats):
        total = 0.0
        for c in cats:
            members = [g for g in pop.columns if mapping[g] == c]
            have = pop[members].sum(axis=1)
            want = pd.Series([target.get((k, c), 0.0) for k in keys], index=keys)
            total += float((have - want).abs().sum())
        return total

    def rate_diff(mapping, cats):
        g2 = group.assign(cat=group.caste_group.map(mapping))
        s = g2.groupby(["cat", "sex"])[["pop_5plus", "literate"]].sum()
        worst = 0.0
        for c in cats:
            for sex_p1, sex_nso in [("Male", "Male"), ("Female", "Female"), ("Total", "Both")]:
                r = 100 * s.loc[(c, sex_p1), "literate"] / s.loc[(c, sex_p1), "pop_5plus"]
                worst = max(worst, abs(r - pub[(c, sex_nso)]))
        return worst

    rows = []
    for g in cw[cw.match_type != "cluster default"].sort_values("pop_5plus", ascending=False).caste_group:
        d, a, n = default[g], assign[g], int(gtot.loc[g, "pop_5plus"])
        back = dict(assign); back[g] = d
        m_now, m_back = district_misfit(assign, [d, a]), district_misfit(back, [d, a])
        r_now, r_back = rate_diff(assign, [d, a]), rate_diff(back, [d, a])
        # plain rule so the label can be checked: a placement is "supported" when putting the group back makes the
        # district fit worse by at least half the group's size AND the rate check worse by 0.2+ points
        worse_dist = (m_back - m_now) >= 0.5 * n
        worse_rate = (r_back - r_now) >= 0.2
        if n < 1000:
            label = "untestable: group too small to move any count or rate visibly"
        elif worse_dist and worse_rate:
            label = "supported by district counts and by the rate check"
        elif worse_dist:
            label = "supported by district counts; rate check inconclusive"
        elif worse_rate:
            label = "supported by the rate check only"
        else:
            label = "weak: neither check clearly separates the two placements"
        rows.append({"caste_group": g, "pop_5plus": n, "phase1_cluster": gtot.loc[g, "cluster"],
                     "default_category": d, "assigned_category": a,
                     "district_misfit_assigned": round(m_now), "district_misfit_if_default": round(m_back),
                     "national_misfit_if_default": n * 2, "max_rate_diff_assigned_pts": round(r_now, 3),
                     "max_rate_diff_if_default_pts": round(r_back, 3),
                     "evidence": label, "literacy_rates_used_to_place_group": "No (counts only; rates used afterwards as a check)"})
    ev = pd.DataFrame(rows)
    ev.to_csv(PROCESSED / "inferred_group_evidence.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 260, "display.max_columns", 20, "display.max_colwidth", 70)
    print(ev.drop(columns=["phase1_cluster", "literacy_rates_used_to_place_group"]).to_string(index=False))


if __name__ == "__main__":
    main()
