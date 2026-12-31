"""Part 2 charts in Python: the same five pages as outputs/Part2_charts.pbix, drawn from outputs/powerbi/*.csv.

Writes (all under outputs/python_charts/, nothing else is touched):
  png/<page>_<chart>[_<sex>].png   one image per chart, one per sex where the page has a Both/Female/Male choice
  part2_charts_interactive.html    one file: 5 page tabs, Both/Female/Male dropdown on page 2, scrolling long charts

No number is made up here: every value is read from the CSVs. Where a chart needs a derived figure
(a gap, a ratio) it comes from the CSV column of that name. Rules kept from the project:
  * male and female are shown separately wherever the source splits them
  * survey literacy (age 6+) and census literacy (age 5+) are never mixed on one axis
  * age bands compare generations in one census, not the same people over time
  * association across groups, not cause; results describe groups, not individuals
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
from common import OUTPUTS, POWERBI  # noqa: E402

OUT = OUTPUTS / "python_charts"
PNG = OUT / "png"

NSO_SRC = ("Source: NSO, Education and Inclusion in Nepal (Thematic Report-XVII), Census 2021, published 2025.")
SIS_SRC = ("Source: Nepal Social Inclusion Survey 2018 (Gurung, Pradhan & Shakya, Tribhuvan University, 2020), "
           "Annex tables 4.4, 5.17A and 5.18. Survey year 2018.")

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
FONT = dict(family="Segoe UI, Arial, sans-serif", size=13, color=INK)
SEXES = ["Both", "Female", "Male"]
SEX_KEY = {"Male": 1, "Female": 2, "Both": 3}
BROAD_COLOURS = ["#332288", "#88ccee", "#44aa99", "#117733", "#999933", "#ddcc77",
                 "#cc6677", "#882255", "#aa4499", "#e69f00", "#7f7f7f"]


def read(name):
    return pd.read_csv(POWERBI / f"{name}.csv", encoding="utf-8-sig", index_col=False)


# ------------------------------------------------------------------ data
cat = read("dim_nso_category").set_index("category_key")
CAT_LABEL, CAT_COLOUR = cat.short_label.to_dict(), cat.colour.to_dict()
NAMED = [k for k in cat.index if bool(cat.loc[k, "is_named_category"])]          # the 7 drawn categories
TOTAL = int(cat.index[cat.short_label == "Nepal total"][0])
ladder = read("fact_education_ladder")
step = read("dim_ladder_step").set_index("step_key").short_label.to_dict()
age = read("fact_literacy_by_age")
fits = read("fact_sis2018_education_outcome_fits")
corr = read("fact_sis2018_education_outcome_correlations")
resid = read("fact_sis2018_residual_by_social_group")
far = read("fact_sis2018_furthest_from_pattern")
outc = read("fact_sis2018_outcomes_long")
food = read("fact_sis2018_food_over_two_thirds")
broad = fits.drop_duplicates("group_key").set_index("group_key").broad_group
BROAD_ORDER = sorted(broad.unique())
BROAD_COL = dict(zip(BROAD_ORDER, BROAD_COLOURS))


def layout(title, sub, width, height, top=100, bottom=120, left=70, right=30):
    return dict(title=dict(text=f"{title}<br><span style='font-size:13px;color:{INK2}'>{sub}</span>",
                           x=0.01, xanchor="left", font=dict(size=18, color=INK)),
                font=FONT, width=width, height=height, paper_bgcolor="#fff", plot_bgcolor="#fff",
                margin=dict(l=left, r=right, t=top, b=bottom),
                hoverlabel=dict(bgcolor="#fff", bordercolor=AXIS, font=dict(color=INK, size=12)))


def note(fig, text, y=-0.12):
    fig.add_annotation(x=0, y=y, xref="paper", yref="paper", xanchor="left", yanchor="top", showarrow=False,
                       align="left", font=dict(size=11, color=INK2), text=text)


def axes(fig, ygrid=True):
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=AXIS)
    fig.update_yaxes(gridcolor=GRID if ygrid else "#fff", zeroline=False, linecolor=AXIS)


# ------------------------------------------------------------------ page 1: education ladder (Census 2021)
def p1_ladder():
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Men", "Women"), horizontal_spacing=0.04)
    for col, sk in enumerate([1, 2], start=1):
        for c in NAMED + [TOTAL]:
            d = ladder[(ladder.category_key == c) & (ladder.sex_key == sk)].sort_values("step_key")
            tot = c == TOTAL
            fig.add_trace(go.Scatter(
                x=[step[s] for s in d.step_key], y=d.percent, mode="lines+markers", name=CAT_LABEL[c], legendgroup=str(c),
                showlegend=col == 1, line=dict(color=CAT_COLOUR[c], width=2 if tot else 3, dash="dash" if tot else "solid"),
                marker=dict(size=8), customdata=d.gap_from_highest_pp,
                hovertemplate=f"<b>{CAT_LABEL[c]}</b><br>%{{x}}: %{{y:.1f}}%<br>"
                              "Gap from highest group: %{customdata:.1f} points<extra></extra>"), row=1, col=col)
    axes(fig)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    fig.update_yaxes(title_text="% of all people aged 5+", row=1, col=1)
    fig.update_layout(**layout("Literacy is only the first rung: far fewer people reach secondary school or a degree",
                               "Share of all people aged 5+ at each step, by caste/ethnic category, men and women shown separately",
                               1250, 780, top=110, bottom=190),
                      legend=dict(orientation="h", y=-0.1, x=0))
    note(fig, "Every step uses the same base (everyone aged 5+, including children still at school), so secondary and degree shares are lower for groups with more children.<br>"
              "'Others, foreigners & not stated' is in the data but not drawn.<br>" + NSO_SRC, y=-0.27)
    return fig


def p1_gap():
    fig = go.Figure()
    for sk, name, colour in [(1, "Men", "#4477aa"), (2, "Women", "#cc6677")]:
        d = ladder[(ladder.step_key == 1) & (ladder.sex_key == sk) & ladder.category_key.isin(NAMED)]
        d = d[d.category_key != 1].sort_values("gap_from_highest_pp")
        fig.add_trace(go.Bar(y=[CAT_LABEL[c] for c in d.category_key], x=d.gap_from_highest_pp, orientation="h", name=name,
                             marker_color=colour, text=d.gap_from_highest_pp.map("{:.1f}".format), textposition="outside",
                             hovertemplate="<b>%{y}</b> (" + name.lower() + ")<br>%{x:.1f} points behind the highest group<extra></extra>"))
    axes(fig, ygrid=False)
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
                      **layout("How far behind the Hill castes in literacy, by sex",
                               "Gap from the highest group, in percentage points, among people aged 5+",
                               900, 640, top=110, bottom=120, left=190, right=60))
    fig.update_xaxes(title_text="Points behind the highest group (literate step)")
    note(fig, "Hill castes are the highest group at this step (gap 0, not drawn). " + NSO_SRC, y=-0.16)
    return fig


def p1_matrix():
    rows = [c for c in NAMED + [8, TOTAL] if c != 1]
    cols = [(s, sk) for sk in (1, 2) for s in (1, 2, 3)]
    z, txt = [], []
    for c in rows:
        zr, tr = [], []
        for s, sk in cols:
            top = ladder[(ladder.category_key == 1) & (ladder.step_key == s) & (ladder.sex_key == sk)].percent.iloc[0]
            me = ladder[(ladder.category_key == c) & (ladder.step_key == s) & (ladder.sex_key == sk)].percent.iloc[0]
            zr.append(top / me)
            tr.append(f"{top / me:.1f}x")
        z.append(zr)
        txt.append(tr)
    fig = go.Figure(go.Heatmap(z=z, text=txt, texttemplate="%{text}", x=[f"{'Men' if sk == 1 else 'Women'}: {step[s]}" for s, sk in cols],
                               y=[CAT_LABEL[c] for c in rows], colorscale=[[0, "#f7f4f9"], [1, "#6a3d9a"]], showscale=False,
                               hovertemplate="%{y}<br>%{x}<br>Hill castes' share is %{text} the category's<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(side="top", tickangle=-30)
    fig.update_layout(**layout("How many times higher the Hill castes' share is",
                               "Hill castes' share of people aged 5+ at each step, divided by each category's share",
                               1000, 700, top=270, bottom=130, left=200, right=60))
    note(fig, "Read '3.0x' as: the Hill castes' share at that step is 3.0 times the category's share.<br>Same base (people aged 5+) in numerator and denominator.<br>" + NSO_SRC, y=-0.03)
    return fig


# ------------------------------------------------------------------ page 2: adults vs children (sex choice)
def age_frame(sex):
    d = age[(age.sex_key == SEX_KEY[sex]) & age.age_band_key.isin([1, 2])]
    return d


def p2_dumbbell(metric, title, sub, xtitle, rows, fmt, sex_choice=True):
    """One chart, three sex traces sets; the dropdown switches which set is visible."""
    fig = go.Figure()
    sets = {}
    for sex in SEXES:
        d = age_frame(sex)
        idx = []
        order = None
        for band, name, mk in [(1, "Adults (18+)", dict(symbol="circle", size=13, line=dict(width=2.5, color=INK), color="#fff")),
                               (2, "Children (under 18)", dict(symbol="circle", size=12, line=dict(width=1, color=INK)))]:
            b = d[d.age_band_key == band].set_index("category_key").loc[rows]
            if order is None:
                order = list(b.index)
            vals = b[metric]
            m = dict(mk)
            if band == 2:
                m["color"] = [CAT_COLOUR[c] for c in b.index]
            fig.add_trace(go.Scatter(x=vals, y=[CAT_LABEL[c] for c in b.index], mode="markers", name=name, marker=m,
                                     showlegend=sex == "Both", visible=sex == "Both",
                                     hovertemplate=f"<b>%{{y}}</b> ({sex.lower()}, {name})<br>%{{x:{fmt}}}<extra></extra>"))
            idx.append(len(fig.data) - 1)
        a = d[d.age_band_key == 1].set_index("category_key").loc[rows][metric]
        c_ = d[d.age_band_key == 2].set_index("category_key").loc[rows][metric]
        for r in rows:
            fig.add_trace(go.Scatter(x=[a[r], c_[r]], y=[CAT_LABEL[r]] * 2, mode="lines", line=dict(color=CAT_COLOUR[r], width=4),
                                     opacity=0.4, hoverinfo="skip", showlegend=False, visible=sex == "Both"))
            idx.append(len(fig.data) - 1)
        sets[sex] = idx
    axes(fig, ygrid=False)
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text=xtitle)
    n = len(fig.data)
    buttons = [dict(label=s, method="update", args=[{"visible": [i in sets[s] for i in range(n)]}]) for s in SEXES]
    fig.update_layout(updatemenus=[dict(buttons=buttons, direction="down", x=1.0, xanchor="right", y=1.18, yanchor="top")] if sex_choice else [],
                      legend=dict(orientation="h", y=-0.12, x=0),
                      **layout(title, sub, 900, 660, top=130, bottom=190, left=170, right=30))
    return fig, sets


def p2_fig(sex, which):
    """Static (PNG) version for one sex, built from the same function with that sex's traces only."""
    fig, sets = which()
    keep = set(sets[sex])
    fig.data = [t for i, t in enumerate(fig.data) if i in keep]
    for t in fig.data:
        t.visible = True
    fig.layout.updatemenus = ()
    fig.layout.title.text = fig.layout.title.text.replace("<br>", f" ({sex.lower() if sex != 'Both' else 'both sexes'})<br>", 1)
    return fig


def p2_literacy():
    rows = NAMED + [TOTAL]
    fig, sets = p2_dumbbell("literacy_rate_pct", "Literacy: adults vs children", "Literacy rate by caste/ethnic category, adults 18+ and children under 18",
                            "Literacy rate (%)", rows, ".1f")
    fig.update_xaxes(range=[0, 100])
    note(fig, "The two bands are different people in one census, not the same people over time.<br>Child values are probably, not provably, the true child data.<br>" + NSO_SRC, y=-0.25)
    return fig, sets


def p2_gap():
    rows = [c for c in NAMED if c != 1]
    fig, sets = p2_dumbbell("gap_from_highest_pp", "Gap from the Hill castes", "Points behind the Hill castes in the same age band and sex",
                            "Points behind the Hill castes", rows, ".1f")
    note(fig, "Each gap uses one age base only (the same band and sex).<br>" + NSO_SRC, y=-0.25)
    return fig, sets


def p2_ratio():
    rows = [c for c in NAMED if c != 1]
    fig, sets = p2_dumbbell("illiteracy_ratio_to_benchmark", "Relative gap: illiteracy vs the Hill castes",
                            "How many times the Hill castes' illiteracy rate, by age band", "Times the Hill castes' illiteracy rate", rows, ".1f")
    note(fig, "A group can close the gap in points yet widen it in relative terms,<br>because the Hill castes' child illiteracy is already low.<br>" + NSO_SRC, y=-0.25)
    return fig, sets


# ------------------------------------------------------------------ page 3: 88 groups, living standards (survey 2018)
cons = outc[outc.measure == "Average annual consumption per person"].set_index("group_key").value
food_pct = food.set_index("group_key").value


def dot_plot(series, title, sub, xtitle, fmt, source_note):
    s = series.sort_values()
    fig = go.Figure()
    for g in BROAD_ORDER:
        sub_s = s[[broad[k] == g for k in s.index]]
        fig.add_trace(go.Scatter(x=sub_s.values, y=list(sub_s.index), mode="markers", name=g, marker=dict(size=9, color=BROAD_COL[g]),
                                 hovertemplate=f"<b>%{{y}}</b><br>{g}<br>%{{x:{fmt}}}<extra></extra>"))
    n = len(s)
    fig.update_yaxes(categoryorder="array", categoryarray=list(s.index), tickfont=dict(size=10), gridcolor=GRID, linecolor=AXIS,
                     range=[-0.7, n - 0.3])
    fig.update_xaxes(title_text=xtitle, title_standoff=8, gridcolor=GRID, zeroline=False, linecolor=AXIS)
    top_px, bot_px = 250, 230
    fig.update_layout(legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, font=dict(size=11), yref="container" if False else "paper"),
                      **layout(title, sub, 950, top_px + bot_px + 17 * n, top=top_px, bottom=bot_px, left=190))
    note(fig, source_note, y=-(95 / (17 * n)))
    return fig


def p3_consumption():
    return dot_plot(cons, "Who is better off? Average annual consumption per person, 88 groups",
                    "NPR per person per year, survey year 2018. Each dot is one group, coloured by broad social group.",
                    "NPR per person per year", ",.0f", "Survey estimates with sampling error; nearby groups cannot be ranked with confidence.<br>" + SIS_SRC.replace("Annex tables", "<br>Annex tables"))


def p3_food():
    return dot_plot(food_pct, "Households spending over two-thirds of consumption on food, 88 groups",
                    "% of households in the group, survey year 2018. Higher = more households under food pressure.",
                    "% of households spending over 2/3 on food", ".1f", "Share of households, not a food share of spending.<br>" + SIS_SRC.replace("Annex tables", "<br>Annex tables"))


def top_bottom(top):
    s = cons.sort_values(ascending=not top).head(10).sort_values(ascending=top)
    fig = go.Figure(go.Bar(y=list(s.index), x=s.values, orientation="h", marker_color=[BROAD_COL[broad[k]] for k in s.index],
                           text=[f"{v:,.0f}" for v in s.values], textposition="outside",
                           hovertemplate="<b>%{y}</b><br>%{x:,.0f} NPR per person per year<extra></extra>"))
    axes(fig, ygrid=False)
    fig.update_xaxes(title_text="NPR per person per year (approximate)", range=[0, s.max() * 1.25])
    fig.update_layout(**layout(f"{'Top' if top else 'Bottom'} 10 groups by consumption (approximate)",
                               "Average annual consumption per person, 2018. Ranks are approximate.", 900, 640, top=110, bottom=190, left=170, right=70))
    note(fig, "Approximate: survey estimates carry sampling error,<br>so groups close in rank could swap places.<br>" + SIS_SRC.replace("Annex tables", "<br>Annex tables"), y=-0.17)
    return fig


# ------------------------------------------------------------------ page 4: schooling vs living standards
def fit_data(outcome):
    return fits[(fits.education_measure == "grade8_18plus") & (fits.outcome == outcome)].set_index("group_key")


def rho(outcome):
    r = corr[(corr.analysis_set == "all_88") & (corr.education_measure == "grade8_18plus") & (corr.outcome == outcome)].iloc[0]
    return r.spearman_rho, r.ci95_low_bootstrap, r.ci95_high_bootstrap


OFF = {'Yholmo': (-45, -20), 'Sherpa': (-10, -35), 'Baramu': (-50, -15), 'Newar': (40, -25), 'Kayastha': (-35, 40),
       'Thakuri': (45, 35), 'Munda/Mudiyari': (-55, 40)}
STRONG = far[far.strong_exception.astype(str) == "True"].group_key.tolist()


def scatter(outcome, title, sub, ytitle, log=False):
    d = fit_data(outcome)
    yobs = np.exp(d.y_observed) if log else d.y_observed
    yfit = np.exp(d.y_fitted) if log else d.y_fitted
    fig = go.Figure()
    for g in BROAD_ORDER:
        m = d.broad_group == g
        fig.add_trace(go.Scatter(x=d.x_education_pct[m], y=yobs[m], mode="markers", name=g, marker=dict(size=9, color=BROAD_COL[g], line=dict(width=0.5, color="#fff")),
                                 text=d.index[m], hovertemplate="<b>%{text}</b><br>Grade 8+: %{x:.1f}%<br>%{y:,.1f}<extra>" + g + "</extra>"))
    o = d.x_education_pct.sort_values()
    fig.add_trace(go.Scatter(x=o, y=yfit[o.index], mode="lines", name="Fitted line (all 88 groups)", line=dict(color=INK, width=2, dash="dash"), hoverinfo="skip"))
    lab = d.loc[[k for k in STRONG if k in d.index]]
    pos = ["top center", "bottom center", "middle right", "middle left", "top right", "bottom left", "top left"]
    for i, (k, r) in enumerate(lab.iterrows()):
        fig.add_annotation(x=r.x_education_pct, y=(np.log10(np.exp(r.y_observed)) if log else r.y_observed), text=k.split(" (")[0],
                           showarrow=True, arrowhead=0, arrowcolor=AXIS, ax=OFF.get(k.split(' (')[0], (30, -30))[0], ay=OFF.get(k.split(' (')[0], (30, -30))[1],
                           font=dict(size=10, color=INK))
    fig.update_xaxes(title_text="Adults 18+ who completed grade 8 or above (%)", gridcolor=GRID, zeroline=False, linecolor=AXIS)
    fig.update_yaxes(title_text=ytitle, gridcolor=GRID, zeroline=False, linecolor=AXIS, type="log" if log else "linear")
    fig.update_layout(legend=dict(orientation="h", y=-0.16, x=0, font=dict(size=11)),
                      **layout(title, sub, 1000 if log else 700, 800 if log else 600, top=110, bottom=250))
    return fig


def p4_main():
    r, lo, hi = rho("consumption")
    fig = scatter("consumption", "Schooling and consumption across 88 survey groups",
                  f"Spearman correlation {r:.2f} (95% interval {lo:.2f} to {hi:.2f}). Association across groups, not a cause. Labelled: strong exceptions.",
                  "Consumption (NPR per person per year, log scale)", log=True)
    note(fig, "Each dot is a group, not a person. Unweighted: a small group counts the same as a large one. Dashed line fitted by this project on all 88 groups (log consumption on schooling).<br>" + SIS_SRC, y=-0.4)
    return fig


def p4_food():
    r, lo, hi = rho("food_share")
    fig = scatter("food_share", "Schooling and food pressure", f"Spearman {r:.2f} (95% interval {lo:.2f} to {hi:.2f}). Association, not cause.",
                  "% of households spending over 2/3 of consumption on food")
    note(fig, "Share of households, not a food share of spending.<br>" + SIS_SRC, y=-0.48)
    return fig


def p4_ppi():
    r, lo, hi = rho("ppi")
    fig = scatter("ppi", "Schooling and the poverty probability index", f"Spearman {r:.2f} (95% interval {lo:.2f} to {hi:.2f}). Association, not cause.",
                  "Poverty probability index (%, modelled; higher = more likely poor)")
    note(fig, "PPI is a modelled likelihood of being below the $1.25 line, not a measured poverty rate.<br>" + SIS_SRC, y=-0.48)
    return fig


# ------------------------------------------------------------------ page 5: above or below the line
def p5_broad():
    d = resid[(resid.education_measure == "grade8_18plus") & (resid.outcome == "consumption")].sort_values("mean_residual_better_off_direction")
    fig = go.Figure()
    lab = [f"{g} (n={int(n)})" for g, n in zip(d.broad_social_group, d.n_groups)]
    fig.add_trace(go.Bar(y=lab, x=d.mean_residual_better_off_direction, orientation="h",
                         marker_color=["#44aa99" if v >= 0 else "#cc6677" for v in d.mean_residual_better_off_direction],
                         name="Mean of groups", customdata=np.c_[d.n_groups, d.smallest, d.largest, d.mean_consumption_vs_line_pct],
                         hovertemplate="<b>%{y}</b> (%{customdata[0]} groups)<br>Mean %{x:.2f} log points (about %{customdata[3]:.1f}% vs the line)<br>"
                                       "Range %{customdata[1]:.2f} to %{customdata[2]:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=d.smallest, y=lab, mode="markers", name="Lowest and highest group", marker=dict(symbol="line-ns", size=14, color=INK, line=dict(width=2, color=INK))))
    fig.add_trace(go.Scatter(x=d.largest, y=lab, mode="markers", name="Highest group", marker=dict(symbol="line-ns", size=14, color=INK, line=dict(width=2, color=INK)), showlegend=False))
    axes(fig, ygrid=False)
    fig.update_xaxes(title_text="Mean distance from the schooling line (log points, 0.1 is about 10%)")
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_layout(legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
                      **layout("Above or below the schooling line, by broad social group",
                               "Right = better off than grade-8 schooling alone suggests; left = worse off. Bars: mean of groups. Ticks: lowest and highest group.",
                               1000, 660, top=130, bottom=170, left=270, right=70))
    note(fig, "n = number of survey groups in that broad group. With 1 to 3 groups, read the range, not the mean. Unweighted group means; association, not cause.<br>" + SIS_SRC, y=-0.2)
    return fig


def p5_exceptions():
    d = far[far.strong_exception.astype(str) == "True"].copy().sort_values("consumption_vs_fitted_pct")
    weaker = d.strong_exception_note.str.contains("0.5 sd")
    fig = go.Figure(go.Bar(y=d.group_key, x=d.consumption_vs_fitted_pct, orientation="h",
                           marker=dict(color=["#44aa99" if v >= 0 else "#cc6677" for v in d.consumption_vs_fitted_pct],
                                       opacity=[0.45 if w else 1 for w in weaker], pattern_shape=["/" if w else "" for w in weaker]),
                           text=[f"{v:+.0f}%" for v in d.consumption_vs_fitted_pct], textposition="outside",
                           hovertemplate="<b>%{y}</b><br>%{x:+.1f}% vs the line<br>%{customdata}<extra></extra>", customdata=d.strong_exception_note))
    axes(fig, ygrid=False)
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_xaxes(title_text="Consumption vs the schooling line (%)", range=[-45, 100])
    fig.update_layout(**layout("Strong exceptions: groups off the line on all three outcomes",
                               "Same direction on consumption, food pressure and poverty index.<br>Hatched = one outcome is within 0.5 sd of the line (weaker case).",
                               900, 640, top=130, bottom=190, left=170, right=60))
    note(fig, "Exceptions describe groups, not individuals; why they sit off the line is not established here.<br>" + SIS_SRC.replace("Annex tables", "<br>Annex tables"), y=-0.17)
    return fig


def p5_context():
    d = far[far.strong_exception.astype(str) == "True"].sort_values("consumption_vs_fitted_pct", ascending=False)
    cols = [("land_owned_pct", "Own land %"), ("women_own_land_pct", "Woman owns land %"), ("sharecropping_pct", "Sharecropping %"),
            ("occ_agriculture_pct", "Agriculture %"), ("occ_casual_labour_pct", "Casual labour %"), ("out_migration_for_work_pct", "Out-migration for work %")]
    cells = [list(d.group_key)] + [[f"{r[c]:.1f}  (rank {int(r[c + '_rank_of_88'])})" if pd.notna(r[c]) else "n/a" for _, r in d.iterrows()] for c, _ in cols]
    fig = go.Figure(go.Table(header=dict(values=["Group"] + [h for _, h in cols], fill_color="#f0f0f0", align="left", font=dict(color=INK, size=12)),
                             cells=dict(values=cells, align="left", height=28, font=dict(color=INK, size=12), fill_color="#fff")))
    fig.update_layout(**layout("Context, not explanation: what the strong exceptions look like on land, work and migration",
                               "Household shares in 2018 with each group's rank among the 88 (1 = highest). Shown beside the result, not as its cause.",
                               1250, 460, top=110, bottom=90, left=20))
    note(fig, "These columns do not explain why a group is off the line; they are context only. " + SIS_SRC, y=-0.02)
    return fig


# ------------------------------------------------------------------ build
def main():
    PNG.mkdir(parents=True, exist_ok=True)
    pages = []   # (tab, [(chart_name, fig, scroll_height or None)])

    def save(fig, name):
        fig.write_image(PNG / f"{name}.png", scale=2)
        print("  saved", name)

    p1 = [("1a_ladder", p1_ladder()), ("1b_gap", p1_gap()), ("1c_ratio_matrix", p1_matrix())]
    p2 = [("2a_literacy", p2_literacy), ("2b_gap", p2_gap), ("2c_ratio", p2_ratio)]
    p3 = [("3a_consumption", p3_consumption()), ("3b_food", p3_food()), ("3c_top10", top_bottom(True)), ("3d_bottom10", top_bottom(False))]
    p4 = [("4a_schooling_consumption", p4_main()), ("4b_schooling_food", p4_food()), ("4c_schooling_ppi", p4_ppi())]
    p5 = [("5a_broad_groups", p5_broad()), ("5b_exceptions", p5_exceptions()), ("5c_context", p5_context())]

    for name, fig in p1 + p3 + p4 + p5:
        save(fig, name)
    for name, fn in p2:
        for sex in SEXES:
            save(p2_fig(sex, fn), f"{name}_{sex.lower()}")

    # interactive file: dropdown on page 2, long charts scroll inside a fixed-height box
    html = {"1. Education ladder": [f for _, f in p1],
            "2. Adults vs children": [fn()[0] for _, fn in p2],
            "3. Who is better off?": [f for _, f in p3],
            "4. Schooling vs consumption": [f for _, f in p4],
            "5. Above or below the line": [f for _, f in p5]}
    tabs, bodies = [], []
    for i, (tab, figs) in enumerate(html.items()):
        tabs.append(f'<button class="tab{" on" if i == 0 else ""}" onclick="show({i})">{tab}</button>')
        parts = []
        for j, f in enumerate(figs):
            tall = f.layout.height and f.layout.height > 900
            div = f.to_html(include_plotlyjs=False, full_html=False, config=dict(displaylogo=False, responsive=False))
            parts.append(f'<div class="card{" scroll" if tall else ""}">{div}</div>')
        extra = ("<p class='hint'>Use the Both / Female / Male menu at the top right of each chart.</p>" if i == 1 else "")
        bodies.append(f'<section id="p{i}" class="{"" if i == 0 else "hide"}">{extra}{"".join(parts)}</section>')
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Who Gets to Grow? Part 2 charts</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f6f6f6;color:{INK}}}
header{{padding:16px 24px;background:#fff;border-bottom:1px solid #ddd}}h1{{margin:0;font-size:20px}}
.tabs{{padding:8px 24px;background:#fff;position:sticky;top:0;z-index:5;border-bottom:1px solid #ddd}}
.tab{{border:1px solid #ccc;background:#fff;padding:7px 12px;margin-right:6px;border-radius:4px;cursor:pointer;font-size:13px}}
.tab.on{{background:#191919;color:#fff;border-color:#191919}}section{{padding:16px 24px}}.hide{{display:none}}
.card{{background:#fff;border:1px solid #e3e3e3;margin:0 0 16px;display:inline-block;vertical-align:top;margin-right:16px;overflow:auto}}
.scroll{{max-height:820px}}.hint{{color:#666;font-size:13px}}</style>
<script>{get_plotlyjs()}</script></head><body>
<header><h1>Who Gets to Grow? Education, caste and economic inequality in Nepal: Part 2 charts</h1>
<div style="color:#666;font-size:13px">Drawn from the project CSVs (the same tables as the Power BI report). Group-level associations, not causes.</div></header>
<div class="tabs">{"".join(tabs)}</div>{"".join(bodies)}
<script>function show(n){{document.querySelectorAll('section').forEach((s,i)=>s.classList.toggle('hide',i!==n));
document.querySelectorAll('.tab').forEach((t,i)=>t.classList.toggle('on',i===n));window.dispatchEvent(new Event('resize'));}}</script>
</body></html>"""
    (OUT / "part2_charts_interactive.html").write_text(page, encoding="utf-8")
    print("Saved", OUT / "part2_charts_interactive.html")


if __name__ == "__main__":
    main()
