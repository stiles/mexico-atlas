"""Map 9. Where are the highest peaks and the active volcanoes?"""
import geopandas as gpd
import matplotlib.patheffects as pe
import numpy as np
import rasterio
from matplotlib.colors import LightSource
from matplotlib.patches import Rectangle
from pyproj import Transformer

from style import CLEAN, MUTED, TEXT, load, national_map, save

RED, ORANGE, GRAY = "#AD422C", "#E99C7C", "#FFFFFF"
SHORT = ["Pico de Orizaba", "Popocatépetl", "Iztaccíhuatl", "Nevado de Toluca", "Sierra Negra", "La Malinche",
         "Nevado de Colima", "Cofre de Perote", "Tláloc", "Tacaná"]
# Smithsonian name: label, x and y offset in points, alignment. Only volcanoes that have erupted since 1500.
LABELS = {
    "Colima": ("Colima, 2019", -9, -5, "right"), "Socorro": ("Socorro, 1994", 0, -15, "center"),
    "Barcena": ("Bárcena, 1953", 0, 9, "center"), "Tacana": ("Tacaná, 1986", -9, -9, "right"),
    "Chichon, El": ("El Chichón, 1982", 0, 9, "center"), "Michoacan-Guanajuato": ("Paricutín, 1952", 4, -15, "center"),
    "Ceboruco": ("Ceboruco, 1875", -9, -3, "right"), "San Martin": ("San Martín, 1796", 9, 3, "left"),
}
states = load("states")
peaks = gpd.read_parquet(CLEAN / "peaks.parquet")
volcanoes = gpd.read_parquet(CLEAN / "volcanoes.parquet")
top = peaks.nlargest(10, "elevation_m").reset_index(drop=True)
for short, full in zip(SHORT, top.name):
    assert short.lower() in full.lower(), (short, full)

# Smithsonian puts one point in the middle of the Michoacán-Guanajuato field. Its last eruption was at Paricutín.
paricutin = peaks[peaks.name == "Volcán Paricutín"].geometry.iloc[0]
volcanoes.loc[volcanoes.name == "Michoacan-Guanajuato", "geometry"] = paricutin

with rasterio.open(CLEAN / "elevation_1km.tif") as src:
    grid, b, crs = src.read(1), src.bounds, src.crs
filled = np.where(np.isfinite(grid), grid, 0)
shade = LightSource(315, 45).hillshade(filled, vert_exag=12, dx=1000, dy=1000)
gray = np.clip(0.90 - 0.10 * np.clip(filled / 4000, 0, 1) - 0.22 * (0.7 - shade), 0.5, 1)
rgba = np.dstack([gray, gray, gray * 0.985, np.isfinite(grid).astype(float)])
halo = [pe.withStroke(linewidth=2.4, foreground="white", alpha=0.9)]
groups = [("Since 1900", RED, volcanoes.last_eruption >= 1900), ("1500 to 1899", ORANGE, volcanoes.last_eruption.between(1500, 1899)),
          ("Before 1500, or date unknown", GRAY, ~(volcanoes.last_eruption >= 1500))]


def draw(ax, scale=1):
    ax.imshow(rgba, extent=(b.left, b.right, b.bottom, b.top), interpolation="lanczos", zorder=1)
    states.boundary.plot(ax=ax, color="white", linewidth=0.7, zorder=2)
    for z, (_, color, mask) in enumerate(reversed(groups)):
        ax.scatter(volcanoes.geometry.x[mask], volcanoes.geometry.y[mask], marker="^", s=62 * scale, color=color,
                   edgecolor=TEXT, linewidth=0.7, zorder=5 + z)
    ax.set_aspect("equal")


def label(ax, xy, text, dx, dy, ha="center", **kw):
    ax.annotate(text, xy, (dx, dy), textcoords="offset points", ha=ha, va="center", path_effects=halo, zorder=9, **{"size": 9, **kw})


fig, ax = national_map(
    "Mexico's 10 highest peaks are all volcanoes",
    "Nine of them line up across the center of the country. The tenth, Tacaná, is on the border with Guatemala.\n"
    f"Triangles show {len(volcanoes)} volcanoes that may have erupted in roughly the past 12,000 years.",
    "Sources: INEGI, main peaks by state; Smithsonian Institution, Global Volcanism Program; Copernicus DEM. Two underwater vents in the "
    "Pacific are not shown.\nSome triangles stand for a whole field of small volcanoes. Popocatépetl was still erupting in 2026, according to "
    "the Smithsonian.", states)
draw(ax)
for v in volcanoes.itertuples():
    if v.name in LABELS:
        text, dx, dy, ha = LABELS[v.name]
        label(ax, (v.geometry.x, v.geometry.y), text, dx, dy, ha)

# Close-up of the center, where most of the highest peaks are.
to_map = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
x0, y0 = to_map.transform(-100.25, 18.72)
x1, y1 = to_map.transform(-96.75, 19.85)
frame = ax.get_position()
wide = 0.385
box_h = wide * frame.width * fig.get_figwidth() * (y1 - y0) / (x1 - x0) / (frame.height * fig.get_figheight())
inset = ax.inset_axes([1 - wide, 0.965 - box_h, wide, box_h])
draw(inset, 1.5)
inset.set(xlim=(x0, x1), ylim=(y0, y1), xticks=[], yticks=[], xlabel="", ylabel="")
for s in inset.spines.values():
    s.set(color=MUTED, linewidth=0.8)
inset.set_title("The center, enlarged", size=10, weight="bold", loc="left")
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor=MUTED, linewidth=0.8, zorder=8))

for i, p in top.iterrows():
    x, y = p.geometry.x, p.geometry.y
    inside = x0 < x < x1 and y0 < y < y1
    a = inset if inside else ax
    a.scatter(x, y, s=14, color=TEXT, edgecolor="white", linewidth=0.6, zorder=10)
    dx, dy = {5: (-10, -6), 7: (0, 10), 10: (12, 2)}.get(i + 1, (11, 5))
    a.annotate(str(i + 1), (x, y), (dx, dy), textcoords="offset points", ha="center", va="center", size=8, weight="bold", color="white",
               bbox=dict(boxstyle="circle,pad=0.22", fc=TEXT, ec="white", lw=0.6), zorder=11)

# Ranked list, over the Gulf.
left, line = 0.745, 0.029
ty = 0.965 - box_h - 0.055
ax.text(left, ty, "Highest peaks, in meters", size=10, weight="bold", transform=ax.transAxes)
for i, p in top.iterrows():
    y = ty - (i + 1) * line
    ax.text(left + 0.018, y, str(i + 1), size=9, weight="bold", ha="right", transform=ax.transAxes)
    ax.text(left + 0.028, y, SHORT[i], size=9, transform=ax.transAxes)
    ax.text(1, y, f"{p.elevation_m:,}", size=9, ha="right", transform=ax.transAxes)

ax.text(0.01, 0.15, "Volcanoes, by last known eruption", size=10, weight="bold", transform=ax.transAxes)
for i, (name, color, mask) in enumerate(groups):
    ax.scatter(0.018, 0.126 - i * 0.031, marker="^", s=62, color=color, edgecolor=TEXT, linewidth=0.7, transform=ax.transAxes)
    ax.text(0.035, 0.126 - i * 0.031, f"{name} ({mask.sum()})", size=9, va="center", transform=ax.transAxes)
ax.scatter(0.018, 0.126 - 3 * 0.031, s=14, color=TEXT, transform=ax.transAxes)
ax.text(0.035, 0.126 - 3 * 0.031, "One of the 10 highest peaks", size=9, va="center", transform=ax.transAxes)
save(fig, "09_peaks_volcanoes")
