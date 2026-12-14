"""Stage 5 - Part 2 charts (caste/ethnicity), Plotly HTML + PNG.

Reads the display tables in outputs/powerbi/ (made by 03_load.py) and writes:
  outputs/charts/chart1_cluster_dumbbell.html / .png
  outputs/charts/chart2_groups_ranked.html / .png
  outputs/powerbi/cluster_colours.json   one colour per cluster, shared by all Part 2 charts

The palette is based on Paul Tol's colour-blind-safe "muted" scheme. Every pair
of coloured clusters was checked under normal vision and simulated
deuteranopia/protanopia (OKLab Delta E): all deuteranopia pairs are >= 8.2,
except Hill Dalit vs the grey "Others" (6.1), which charts also label by name.
"""
import json

import plotly.graph_objects as go

from common import OUTPUTS

import pandas as pd

POWERBI = OUTPUTS / "powerbi"
CHARTS = OUTPUTS / "charts"

SOURCE = "Source: National Population and Housing Census 2021, NSO. Population aged 5+."
SMALL_GROUP_THRESHOLD = 10_000

CLUSTER_COLOURS = {
    "Madhesi Dalit": "#882255",
    "Hill Dalit": "#cc6677",
    "Madhesi other castes": "#ddcc77",
    "Madhesi Brahmin/Rajput": "#999933",
    "Tarai Janajati": "#97c4aa",
    "Mountain/Hill Janajati": "#117733",
    "Hill Chhetri": "#88ccee",
    "Hill Brahmin": "#332288",
    "Newar": "#aa4499",
    "Muslim": "#e69f00",
    "Others": "#9c9c9c",
}

INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
FONT = dict(family="Segoe UI, Arial, sans-serif", size=13, color=INK)


def base_layout(title: str, height: int) -> dict:
    return dict(
        title=dict(text=title, x=0.01, xanchor="left", font=dict(size=19, color=INK)),
        font=FONT, height=height, width=1100,
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(color=INK, size=12)),
    )


def save(fig: go.Figure, name: str) -> None:
    fig.write_html(CHARTS / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(CHARTS / f"{name}.png", scale=2)
    print(f"Saved outputs/charts/{name}.html and .png")


# ---------- Chart 1: cluster dumbbell ----------
def chart1(clusters: pd.DataFrame, nepal: pd.Series) -> go.Figure:
    df = clusters.sort_values("sort_order")
    # The title makes two claims; stop if the data no longer supports them
    assert df.iloc[0]["cluster"] == "Madhesi Dalit", "Madhesi Dalit is no longer the lowest cluster"
    assert (df["gender_gap_points"] > 0).all(), "women no longer trail men in every cluster"

    names = [c + (" *" if note else "") for c, note in zip(df["cluster"], df["display_note"].fillna(""))]
    colours = df["cluster"].map(CLUSTER_COLOURS)
    hover = [f"<b>{c}</b><br>Women: {f:.1f}%<br>Men: {m:.1f}%<br>Gap: {g:.1f} points<br>"
             f"Total: {t:.1f}%<br>Population 5+: {p:,.0f}<extra></extra>"
             for c, f, m, g, t, p in zip(df["cluster"], df["female_rate"], df["male_rate"],
                                         df["gender_gap_points"], df["total_rate"], df["pop_5plus"])]

    fig = go.Figure()
    for name, f, m, colour in zip(names, df["female_rate"], df["male_rate"], colours):
        fig.add_trace(go.Scatter(x=[f, m], y=[name, name], mode="lines", showlegend=False,
                                 line=dict(color=colour, width=3), hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=df["female_rate"], y=names, mode="markers", showlegend=False,
        marker=dict(size=13, color="#ffffff", line=dict(color=colours, width=2.5)),
        hovertemplate=hover))
    fig.add_trace(go.Scatter(
        x=df["male_rate"], y=names, mode="markers", showlegend=False,
        marker=dict(size=13, color=colours, line=dict(color="#ffffff", width=1.5)),
        hovertemplate=hover))
    # Legend keys in neutral grey: the shape (open/filled) carries the sex, not the colour
    for label, fill in [("Women", "#ffffff"), ("Men", INK_2)]:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=label,
                                 marker=dict(size=13, color=fill, line=dict(color=INK_2, width=2.5))))

    # Gap labels in their own column at the right edge, clear of the reference lines
    for name, gap in zip(names, df["gender_gap_points"]):
        fig.add_annotation(x=1.0, xref="paper", xanchor="left", xshift=12, y=name,
                           showarrow=False, text=f"{gap:.1f} pts", font=dict(size=12, color=INK_2))
    fig.add_annotation(x=1.0, xref="paper", xanchor="left", xshift=12, y=1.0, yref="paper",
                       yanchor="bottom", showarrow=False, text="<b>Gap</b>",
                       font=dict(size=12, color=INK_2))

    for sex, label in [("Female", "Nepal, women"), ("Male", "Nepal, men")]:
        x = nepal[sex]
        fig.add_vline(x=x, line=dict(color=INK_2, width=1.2, dash="dash"))
        fig.add_annotation(x=x, y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                           text=f"{label} {x:.1f}%", font=dict(size=11, color=INK_2))

    notes = [f"* {c}: {n}" for c, n in zip(df["cluster"], df["display_note"].fillna("")) if n]
    footer = "<br>".join(notes + [SOURCE])
    fig.add_annotation(x=0, y=-0.13, xref="paper", yref="paper", xanchor="left", yanchor="top",
                       align="left", showarrow=False, text=footer, font=dict(size=11, color=INK_2))

    fig.update_layout(**base_layout("Madhesi Dalits trail every other group, "
                                    "and women trail men in every cluster", 640))
    fig.update_layout(margin=dict(l=190, r=95, t=110, b=110),
                      legend=dict(orientation="h", x=0, y=1.1, xanchor="left",
                                  font=dict(color=INK_2)))
    fig.update_xaxes(title=dict(text="Literacy rate (%)", font=dict(color=INK_2)),
                     range=[35, 100], ticksuffix="%", gridcolor=GRID, zeroline=False,
                     linecolor=AXIS, tickfont=dict(color=INK_2))
    fig.update_yaxes(autorange="reversed", tickfont=dict(color=INK), showgrid=False)
    return fig


# ---------- Chart 2: all groups ranked ----------
MEASURES = {"Total": "total_rate", "Male": "male_rate", "Female": "female_rate"}


def chart2(groups: pd.DataFrame, clusters: pd.DataFrame, nepal: pd.Series) -> go.Figure:
    df = groups[~groups["small_group"]].copy()
    cluster_order = clusters.sort_values("sort_order")["cluster"].tolist()
    lo, hi = df.nsmallest(1, "total_rate").iloc[0], df.nlargest(1, "total_rate").iloc[0]
    title = (f"From {lo['caste_group']} ({lo['total_rate']:.1f}%) to {hi['caste_group']} "
             f"({hi['total_rate']:.1f}%): a {hi['total_rate'] - lo['total_rate']:.0f}-point "
             f"range across groups")

    custom = df[["cluster", "total_rate", "male_rate", "female_rate",
                 "gender_gap_points", "pop_5plus"]].to_numpy()
    df["custom"] = list(custom)
    hover = ("<b>%{y}</b><br>%{customdata[0]}<br>Total: %{customdata[1]:.1f}%<br>"
             "Men: %{customdata[2]:.1f}%<br>Women: %{customdata[3]:.1f}%<br>"
             "Gap: %{customdata[4]:.1f} points<br>Population 5+: %{customdata[5]:,.0f}<extra></extra>")

    fig = go.Figure()
    for cluster in cluster_order:
        part = df[df["cluster"] == cluster]
        if part.empty:
            continue
        fig.add_trace(go.Bar(
            x=part["total_rate"], y=part["caste_group"], orientation="h", name=cluster,
            marker=dict(color=CLUSTER_COLOURS[cluster], cornerradius=3),
            customdata=list(part["custom"]), hovertemplate=hover))

    # Dropdown = Plotly's version of a field parameter: switch Total / Male / Female
    buttons = []
    for label, col in MEASURES.items():
        order = df.sort_values(col)["caste_group"].tolist()
        xs = [df[df["cluster"] == c][col].tolist() for c in cluster_order
              if not df[df["cluster"] == c].empty]
        buttons.append(dict(label=label, method="update", args=[
            {"x": xs},
            {"yaxis.categoryarray": order,
             "shapes[0].x0": nepal[label], "shapes[0].x1": nepal[label],
             "annotations[0].x": nepal[label],
             "annotations[0].text": f"Nepal {label.lower()} {nepal[label]:.1f}%",
             "xaxis.title.text": f"{label} literacy rate (%)"}]))

    fig.add_vline(x=nepal["Total"], line=dict(color=INK, width=1.2, dash="dash"))
    fig.add_annotation(x=nepal["Total"], y=1.0, yref="paper", yanchor="bottom",
                       showarrow=False, text=f"Nepal total {nepal['Total']:.1f}%",
                       font=dict(size=11, color=INK))
    fig.add_annotation(x=0, y=-0.045, xref="paper", yref="paper", xanchor="left", yanchor="top",
                       align="left", showarrow=False, font=dict(size=11, color=INK_2),
                       text=f"Groups with fewer than {SMALL_GROUP_THRESHOLD:,} people aged 5+ "
                            f"are left out ({int(groups['small_group'].sum())} groups).<br>{SOURCE}")

    fig.update_layout(**base_layout(title, 1800))
    fig.update_layout(
        title=dict(y=0.99, yanchor="top"),
        barmode="overlay", bargap=0.2,
        margin=dict(l=210, r=40, t=200, b=120),
        legend=dict(orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom",
                    font=dict(color=INK_2, size=12), traceorder="normal"),
        updatemenus=[dict(buttons=buttons, direction="right", type="buttons", showactive=True,
                          x=0, xanchor="left", y=1.085, yanchor="bottom",
                          bgcolor="#ffffff", bordercolor=AXIS, font=dict(color=INK))])
    fig.update_xaxes(title=dict(text="Total literacy rate (%)", font=dict(color=INK_2)),
                     range=[0, 100], ticksuffix="%", gridcolor=GRID, zeroline=False,
                     linecolor=AXIS, tickfont=dict(color=INK_2))
    fig.update_yaxes(categoryorder="array", categoryarray=df.sort_values("total_rate")["caste_group"],
                     autorange="reversed", tickfont=dict(size=11, color=INK), showgrid=False)
    return fig


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    clusters = pd.read_csv(POWERBI / "cluster_literacy.csv")
    groups = pd.read_csv(POWERBI / "group_literacy.csv")
    nepal = pd.read_csv(POWERBI / "national_reference.csv").set_index("sex")["literacy_rate"]

    assert set(clusters["cluster"]) == set(CLUSTER_COLOURS), "every cluster needs a colour"
    with open(POWERBI / "cluster_colours.json", "w", encoding="utf-8") as f:
        json.dump({c: CLUSTER_COLOURS[c] for c in clusters.sort_values("sort_order")["cluster"]},
                  f, indent=2)
    print("Saved outputs/powerbi/cluster_colours.json")

    save(chart1(clusters, nepal), "chart1_cluster_dumbbell")
    save(chart2(groups, clusters, nepal), "chart2_groups_ranked")


if __name__ == "__main__":
    main()