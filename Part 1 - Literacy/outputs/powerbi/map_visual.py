# Power BI Python visual: Nepal literacy map with labels
# Fields: region (or province) + Literacy Rate
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

FOLDER = r"C:\Users\hp\Desktop\nepal-literacy-gaps\Part 1 - Literacy\outputs\powerbi"

# Colour bands (literacy %), low = red, high = green
BANDS = [0, 65, 70, 75, 80, 85, 100]
COLORS = ["#b2182b", "#ef8a62", "#fddbc7", "#d9f0d3", "#7fbf7b", "#1b7837"]
LABELS = ["Below 65%", "65-70%", "70-75%", "75-80%", "80-85%", "85% and above"]

key = "region" if "region" in dataset.columns else "province"
shapes = gpd.read_file(fr"{FOLDER}\nepal_{'regions' if key == 'region' else 'provinces'}.topojson")
data = shapes.merge(dataset, on=key, how="left")

fig, ax = plt.subplots(figsize=(12, 6.5))
data.plot(ax=ax, column="Literacy Rate", cmap=ListedColormap(COLORS),
          norm=BoundaryNorm(BANDS, len(COLORS)), edgecolor="#404040", linewidth=0.8,
          missing_kwds={"color": "#eeeeee"})

# Small shapes get their label moved (x, y offset in degrees) with a line pointing in
OUTSIDE = {
    "Bagmati - Kathmandu Valley": (0.8, -1.25),
    "Gandaki - Terai": (-0.55, -0.75),
    "Bagmati - Terai": (0.05, -0.85),
    "Bagmati - Mountain": (0.35, 0.45),
}
BOX = dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.75)

for _, row in data.iterrows():
    if row["Literacy Rate"] != row["Literacy Rate"]:   # no data (NaN)
        continue
    name = row[key].replace(" - ", "\n")
    text = f"{name}\n{row['Literacy Rate']:.1f}%"
    point = row.geometry.representative_point()
    if row[key] in OUTSIDE:
        dx, dy = OUTSIDE[row[key]]
        ax.annotate(text, (point.x, point.y), (point.x + dx, point.y + dy),
                    ha="center", va="center", fontsize=8, fontweight="bold", bbox=BOX,
                    arrowprops=dict(arrowstyle="-", color="#404040", lw=0.8))
    else:
        ax.annotate(text, (point.x, point.y), ha="center", va="center",
                    fontsize=8, fontweight="bold", bbox=BOX)

ax.legend(handles=[Patch(facecolor=c, edgecolor="#404040", label=l) for c, l in zip(COLORS, LABELS)],
          loc="lower left", fontsize=8, frameon=False, title="Literacy rate")
ax.set_axis_off()
fig.text(0.01, 0.01, "Source: National Population and Housing Census 2021, NSO. Boundaries: geoJSON-Nepal (MIT)",
         fontsize=7, color="#555555")
plt.tight_layout()
plt.show()