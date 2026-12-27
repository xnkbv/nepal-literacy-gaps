"""Step 4 - Power BI tables and two charts for the ladder and the generational check.

Writes to outputs/powerbi/:
  dim_nso_category.csv, dim_sex.csv, dim_age_band.csv, dim_ladder_step.csv
  fact_literacy_by_age.csv, fact_education_ladder.csv, fact_generational_change.csv
  bridge_group_category.csv      Phase 1 group -> NSO category (joins to Part 1's dim_group on caste_group)
  nso_category_colours.json
and to outputs/charts/:
  chart1_education_ladder.html / .png
  chart2_gap_by_age.html / .png

The facts hold PUBLISHED rates. Rates are not additive: do not SUM them in Power BI.
Use "Don't summarize" or MAX/AVERAGE of a single row with category, sex and age band all filtered.
"""
import json

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common import PROCESSED, POWERBI, CHARTS, NSO_CATEGORIES, NSO_SOURCE

NAMED = list(NSO_CATEGORIES)[:7]
COLOURS = {   # same hues as the matching Part 1 clusters; Part 1's Dalit/Janajati colours are reused
    "Hill Castes": "#332288", "Madhesh/Tarai Castes": "#ddcc77", "Mountain/Hill Janajatis": "#117733",
    "Tarai Janajatis": "#97c4aa", "Hill Dalits": "#cc6677", "Madhesh/Tarai Dalits": "#882255",
    "Religious/Linguistic groups": "#e69f00", "Others, Foreigners & Not Stated": "#9c9c9c", "Total": "#191919",
}
SHORT = {"Hill Castes": "Hill castes", "Madhesh/Tarai Castes": "Madhesh/Tarai castes",
         "Mountain/Hill Janajatis": "Mountain/Hill Janajatis", "Tarai Janajatis": "Tarai Janajatis",
         "Hill Dalits": "Hill Dalits", "Madhesh/Tarai Dalits": "Madhesh/Tarai Dalits",
         "Religious/Linguistic groups": "Religious/linguistic groups",
         "Others, Foreigners & Not Stated": "Others, foreigners & not stated", "Total": "Nepal total"}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
FONT = dict(family="Segoe UI, Arial, sans-serif", size=13, color=INK)


# ---------------------------------------------------------------- Power BI tables
def powerbi_tables():
    POWERBI.mkdir(parents=True, exist_ok=True)
    cw = pd.read_csv(PROCESSED / "caste_crosswalk.csv")
    ladder = pd.read_csv(PROCESSED / "education_ladder.csv")
    gen = pd.read_csv(PROCESSED / "generational_gap.csv")
    chg = pd.read_csv(PROCESSED / "generational_gap_change.csv")

    cats = list(NSO_CATEGORIES) + ["Total"]
    members = cw.groupby("nso_category").agg(n_groups=("caste_group", "count"), pop_5plus=("pop_5plus", "sum"),
                                              phase1_clusters=("phase1_cluster", lambda s: "; ".join(sorted(set(s)))))
    dim_cat = pd.DataFrame({"category_key": range(1, len(cats) + 1), "category": cats,
                            "short_label": [SHORT[c] for c in cats], "sort_order": range(1, len(cats) + 1),
                            "is_named_category": [c in NAMED for c in cats],
                            "colour": [COLOURS[c] for c in cats]})
    dim_cat = dim_cat.merge(members, left_on="category", right_index=True, how="left")
    dim_cat.to_csv(POWERBI / "dim_nso_category.csv", index=False, encoding="utf-8-sig")
    ck = dict(zip(dim_cat.category, dim_cat.category_key))

    dim_sex = pd.DataFrame({"sex_key": [1, 2, 3], "sex": ["Male", "Female", "Both"]})
    dim_sex.to_csv(POWERBI / "dim_sex.csv", index=False, encoding="utf-8-sig")
    sk = dict(zip(dim_sex.sex, dim_sex.sex_key))

    dim_age = pd.DataFrame({
        "age_band_key": [1, 2, 3], "age_band": ["Adult", "Child", "Overall"],
        "age_definition": ["18+ years", "<18 years (ages 5-17)", "5+ years"], "sort_order": [1, 2, 3],
        "use": ["Older generation (all adults, so includes people of every age above 18)",
                "Younger generation (children under 18; literacy is asked from age 5). Child values are probably, not provably, the real child data: see docs/nso_report_checks.md",
                "Everyone aged 5+ (the Phase 1 base). Adult + Child = Overall"]})
    dim_age.to_csv(POWERBI / "dim_age_band.csv", index=False, encoding="utf-8-sig")
    ak = dict(zip(dim_age.age_band, dim_age.age_band_key))

    steps = ladder[["step_order", "step", "denominator"]].drop_duplicates().rename(columns={"step_order": "step_key"})
    steps["short_label"] = steps.step_key.map({1: "Literate", 2: "Secondary or higher", 3: "Bachelor and higher"})
    steps.to_csv(POWERBI / "dim_ladder_step.csv", index=False, encoding="utf-8-sig")

    f_age = gen.assign(category_key=gen.category.map(ck), sex_key=gen.sex.map(sk), age_band_key=gen.age_band.map(ak))
    f_age = f_age[["category_key", "age_band_key", "sex_key", "literacy_rate_pct", "highest_category",
                   "highest_category_rate_pct", "gap_from_highest_pp", "female_minus_male_pp",
                   "illiteracy_rate_pct", "benchmark_illiteracy_rate_pct", "illiteracy_ratio_to_benchmark",
                   "ratio_max_rounding_error_pct", "female_to_male_illiteracy_ratio", "qa_flag"]]
    f_age.to_csv(POWERBI / "fact_literacy_by_age.csv", index=False, encoding="utf-8-sig")

    f_lad = ladder.assign(category_key=ladder.category.map(ck), sex_key=ladder.sex.map(sk))
    f_lad = f_lad.rename(columns={"step_order": "step_key"})[
        ["category_key", "sex_key", "step_key", "percent", "highest_category", "gap_from_highest_pp", "derived", "pdf_page"]]
    f_lad.to_csv(POWERBI / "fact_education_ladder.csv", index=False, encoding="utf-8-sig")

    f_chg = chg.assign(category_key=chg.category.map(ck), sex_key=chg.sex.map(sk))[
        ["category_key", "sex_key", "rate_adult_18plus_pct", "rate_child_under18_pct",
         "gap_adult_18plus_pp", "gap_child_under18_pp", "change_in_gap_pp",
         "illiteracy_ratio_adult", "illiteracy_ratio_child"]]
    f_chg.to_csv(POWERBI / "fact_generational_change.csv", index=False, encoding="utf-8-sig")

    bridge = cw.assign(category_key=cw.nso_category.map(ck))[
        ["caste_group", "phase1_cluster", "nso_category", "category_key", "match_type", "flag"]]
    bridge.to_csv(POWERBI / "bridge_group_category.csv", index=False, encoding="utf-8-sig")
    (POWERBI / "nso_category_colours.json").write_text(json.dumps(COLOURS, indent=2), encoding="utf-8")
    print("Saved 4 dimensions, 3 facts, bridge_group_category.csv and colours to outputs/powerbi/")
    for f in [f_age, f_lad, f_chg, bridge]:
        assert f.filter(like="category_key").notna().all().all(), "a row did not link to dim_nso_category"


# ---------------------------------------------------------------- charts
def base_layout(title, subtitle, height):
    return dict(
        title=dict(text=f"{title}<br><span style='font-size:13px;color:{INK_2}'>{subtitle}</span>",
                   x=0.01, xanchor="left", font=dict(size=19, color=INK)),
        font=FONT, height=height, width=1100, paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(color=INK, size=12)))


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.write_html(CHARTS / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(CHARTS / f"{name}.png", scale=2)
    print(f"Saved outputs/charts/{name}.html and .png")


def chart1(ladder):
    """The ladder: share of people aged 5+ at each step, men and women side by side."""
    named = ladder[ladder.category.isin(NAMED + ["Total"])]
    for (cat, sex), d in named.groupby(["category", "sex"]):       # the title says each step is lower than the last
        d = d.sort_values("step_order")
        assert d.percent.is_monotonic_decreasing, f"{cat} {sex}: a higher step is not lower than the one below it"
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Men", "Women"), horizontal_spacing=0.04)
    labels = ["Literate", "Secondary or higher", "Bachelor and higher"]
    for col, sex in enumerate(["Male", "Female"], start=1):
        for cat in NAMED + ["Total"]:
            d = named[(named.category == cat) & (named.sex == sex)].sort_values("step_order")
            is_total = cat == "Total"
            fig.add_trace(go.Scatter(
                x=labels, y=d.percent, mode="lines+markers", name=SHORT[cat], legendgroup=cat,
                showlegend=(col == 1), line=dict(color=COLOURS[cat], width=2 if is_total else 3, dash="dash" if is_total else "solid"),
                marker=dict(size=8, color=COLOURS[cat]),
                customdata=d[["denominator", "gap_from_highest_pp"]].values,
                hovertemplate=f"<b>{SHORT[cat]}</b> ({sex.lower()})<br>%{{x}}: %{{y:.1f}}%<br>"
                              "Gap from the highest group: %{customdata[1]:.1f} points<br>"
                              "Base: %{customdata[0]}<extra></extra>"), row=1, col=col)
    fig.update_yaxes(range=[0, 100], ticksuffix="%", gridcolor=GRID, zeroline=False, linecolor=AXIS)
    fig.update_xaxes(showgrid=False, linecolor=AXIS)
    fig.update_yaxes(title_text="% of all people aged 5+", row=1, col=1)
    fig.update_layout(**base_layout(
        "Literacy is only the first rung: far fewer people in every group reach secondary school or a degree",
        "Share of all people aged 5+ at each step, by caste/ethnic category. Women are below men at every step shown.",
        720), legend=dict(orientation="h", y=-0.12, x=0, font=dict(size=12)), margin=dict(l=70, r=30, t=110, b=210))
    fig.add_annotation(x=0, y=-0.36, xref="paper", yref="paper", showarrow=False, xanchor="left", align="left",
                       font=dict(size=11, color=INK_2),
                       text=("All three steps use the same base: everyone aged 5+, including children still at school, so secondary and degree shares are "
                             "pulled down for<br>groups with more children. 'Secondary or higher' = highest level reached is grades 9-12 plus bachelor and higher "
                             "(sum of two printed shares, ±0.1). Level = current grade for people still at school. 'Others, foreigners<br>& not stated' is in the data but not drawn. "
                             f"{NSO_SOURCE}, Tables 5.2 and A4.2."))
    return fig


def chart2(change, gen):
    """Generational check: gap from the highest category among adults (18+) and children (<18)."""
    named = change[change.category.isin(NAMED)]
    top = gen[gen.age_band.isin(["Adult", "Child"]) & gen.sex.isin(["Male", "Female"])]
    assert (top.highest_category == "Hill Castes").all(), "benchmark is no longer Hill castes in every band"
    ok = named[named.category != "Hill Castes"]
    assert (ok.change_in_gap_pp < 0).all(), "a gap in points did not narrow; the title would be wrong"
    widened = ["Madhesh/Tarai Castes", "Madhesh/Tarai Dalits", "Religious/Linguistic groups"]
    w = ok[ok.category.isin(widened)]
    assert (w.illiteracy_ratio_child > w.illiteracy_ratio_adult).all(), "the relative gap no longer widens for those groups"
    for sex in ["Male", "Female"]:
        d = ok[ok.sex == sex]
        assert d.loc[d.gap_child_under18_pp.idxmax(), "category"] == "Madhesh/Tarai Dalits"

    cats = (ok[ok.sex == "Female"].sort_values("gap_adult_18plus_pp").category.tolist())   # largest gap at the top
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Men", "Women"), horizontal_spacing=0.04)
    for col, sex in enumerate(["Male", "Female"], start=1):
        d = ok[ok.sex == sex].set_index("category").loc[cats]
        for cat, r in d.iterrows():
            fig.add_trace(go.Scatter(x=[r.gap_child_under18_pp, r.gap_adult_18plus_pp], y=[SHORT[cat]] * 2, mode="lines",
                                     line=dict(color=COLOURS[cat], width=4), opacity=0.45, showlegend=False, hoverinfo="skip"), row=1, col=col)
        fig.add_trace(go.Scatter(
            x=d.gap_adult_18plus_pp, y=[SHORT[c] for c in d.index], mode="markers", name="Adults (18+)", showlegend=(col == 1),
            marker=dict(size=12, color="#ffffff", line=dict(color=INK, width=2.5)),
            customdata=d[["rate_adult_18plus_pct", "illiteracy_ratio_adult"]].values,
            hovertemplate="<b>%{y}</b> (" + sex.lower() + ", adults 18+)<br>Literacy: %{customdata[0]:.1f}%<br>"
                          "Behind Hill castes by %{x:.1f} points<br>Illiteracy: %{customdata[1]:.1f}x the Hill castes' rate<extra></extra>"), row=1, col=col)
        fig.add_trace(go.Scatter(
            x=d.gap_child_under18_pp, y=[SHORT[c] for c in d.index], mode="markers", name="Children (under 18)", showlegend=False,
            marker=dict(size=12, color=[COLOURS[c] for c in d.index], line=dict(color=INK, width=1)),
            customdata=d[["rate_child_under18_pct", "change_in_gap_pp", "illiteracy_ratio_child"]].values,
            hovertemplate="<b>%{y}</b> (" + sex.lower() + ", children under 18)<br>Literacy: %{customdata[0]:.1f}%<br>"
                          "Behind Hill castes by %{x:.1f} points (%{customdata[1]:.1f} from the adult gap)<br>"
                          "Illiteracy: %{customdata[2]:.1f}x the Hill castes' rate<extra></extra>"), row=1, col=col)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="Children under 18, coloured by category",
                             marker=dict(size=12, color="#9c9c9c", line=dict(color=INK, width=1))), row=1, col=1)
    fig.update_xaxes(range=[0, 46], title_text="Points behind the Hill castes (same age band, same sex)", gridcolor=GRID, zeroline=False, linecolor=AXIS)
    fig.update_yaxes(showgrid=False, linecolor=AXIS, autorange=True)
    fig.update_layout(**base_layout(
        "In points, children are much closer to Hill castes than adults are, but Madhesh/Tarai Dalits remain furthest behind",
        "Gap from Hill castes in literacy rate, by caste/ethnic category. Older band: everyone aged 18+. Younger band: children under 18 (ages 5-17).", 780),
        legend=dict(orientation="h", y=-0.19, x=0, font=dict(size=12)), margin=dict(l=190, r=30, t=120, b=280))
    fig.add_annotation(x=0, y=-0.29, xref="paper", yref="paper", showarrow=False, xanchor="left", yanchor="top", align="left",
                       font=dict(size=11, color=INK_2),
                       text=("Measured against the Hill castes' own illiteracy instead, the gap WIDENED for Madhesh/Tarai castes, Madhesh/Tarai Dalits and<br>"
                             "religious/linguistic groups (Madhesh/Tarai Dalit men: illiteracy 4.2x the Hill castes' rate among adults, 9.6x among children),<br>"
                             "because Hill castes' child illiteracy is only 2.1%. Hover for ratios.<br>"
                             "Hill castes are the highest in both bands for men and women, so they are the benchmark (gap 0). Each gap uses rates from one age base only.<br>"
                             "The bands are different people in one census, not the same people followed over time. Child values are probably, not provably,<br>"
                             "correct (Table 5.2's adolescent column is a copy of them). Rates have 1 decimal.<br>"
                             f"{NSO_SOURCE}, Table 5.2."))
    return fig


def main():
    powerbi_tables()
    ladder = pd.read_csv(PROCESSED / "education_ladder.csv")
    gen = pd.read_csv(PROCESSED / "generational_gap.csv")
    chg = pd.read_csv(PROCESSED / "generational_gap_change.csv")
    save(chart1(ladder), "chart1_education_ladder")
    save(chart2(chg, gen), "chart2_gap_by_age")


if __name__ == "__main__":
    main()
