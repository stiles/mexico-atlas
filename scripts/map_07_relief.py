"""Map 7. What does the country look like in relief, without state borders?"""
import matplotlib.patheffects as pe
import numpy as np
import rasterio
from matplotlib.colors import LightSource, LinearSegmentedColormap, Normalize
from pyproj import Transformer

from relief import draw_border
from style import CLEAN, load, national_map, save

# metres: color. Greens for lowlands, ochres for plateaus, browns and white for high mountains.
COLORS = [(0, "#5E8F6B"), (300, "#A4C18A"), (800, "#E6DDA6"), (1500, "#DDBB6C"), (2200, "#B98242"),
          (3000, "#8A5A3A"), (4000, "#C9BDB5"), (5000, "#FFFFFF")]
TOP = COLORS[-1][0]
# label, longitude, latitude, rotation
LABELS = [
    ("SIERRA MADRE OCCIDENTAL", -106.4, 25.9, -57), ("SIERRA MADRE ORIENTAL", -100.0, 24.3, -62),
    ("SIERRA MADRE DEL SUR", -99.6, 17.35, -20), ("CENTRAL PLATEAU", -102.7, 24.4, 0),
    ("VOLCANIC BELT", -100.9, 19.55, -5), ("YUCATÁN\nPENINSULA", -89.2, 20.0, 0),
    ("BAJA CALIFORNIA\nPENINSULA", -115.9, 28.6, 0), ("CHIAPAS\nHIGHLANDS", -92.5, 16.65, 0),
    ("ISTHMUS OF\nTEHUANTEPEC", -94.9, 15.3, 0),
]
states = load("states")
with rasterio.open(CLEAN / "elevation_1km.tif") as src:
    grid, b, crs = src.read(1), src.bounds, src.crs
land = grid[np.isfinite(grid)]
filled = np.where(np.isfinite(grid), grid, 0)
cmap = LinearSegmentedColormap.from_list("relief", [(m / TOP, c) for m, c in COLORS])
rgb = cmap(Normalize(0, TOP)(np.clip(filled, 0, TOP)))[..., :3]
# Two lights, so slopes facing away from the main one keep some shape. Heights are exaggerated.
shade = sum(w * LightSource(az, 45).hillshade(filled, vert_exag=12, dx=1000, dy=1000) for az, w in [(315, .75), (45, .25)])
shade = np.clip(0.45 + 0.8 * shade, 0, 1.18)[..., None]
rgba = np.dstack([np.clip(rgb * shade, 0, 1), np.isfinite(grid).astype(float)])

fig, ax = national_map(
    "Just over half of Mexico is above 1,000 meters",  # 51.0%, printed by clean_elevation.py
    f"The average elevation is {land.mean():,.0f} meters. Mountain ranges run down both sides of a high central plateau,\n"
    "and a belt of volcanoes crosses the country along the plateau's southern edge.",
    "Source: Copernicus DEM, 90 m, averaged to 1 km. © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, "
    "provided under COPERNICUS\nby the European Union and ESA; all rights reserved. Slopes are exaggerated. "
    "Outline from INEGI.", states)
ax.imshow(rgba, extent=(b.left, b.right, b.bottom, b.top), interpolation="lanczos", zorder=1)
draw_border(ax, "#5A5A5A")
ax.set_aspect("equal")
halo = [pe.withStroke(linewidth=2.2, foreground="white", alpha=0.75)]
to_map = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
for text, lon, lat, angle in LABELS:
    ax.text(*to_map.transform(lon, lat), text, size=8, weight="semibold", rotation=angle, ha="center", va="center",
            path_effects=halo, linespacing=1.2, zorder=3)
px, py = to_map.transform(-97.268, 19.030)
ax.annotate("Pico de Orizaba,\nMexico's highest peak", (px, py), (px + 270_000, py + 210_000), size=9, va="center",
            arrowprops=dict(arrowstyle="-", color="#262626", lw=0.8), zorder=3)

key = ax.inset_axes([0.68, 0.90, 0.32, 0.035])
key.imshow(np.linspace(0, TOP, 500)[None], cmap=cmap, aspect="auto", extent=(0, TOP, 0, 1))
key.set(yticks=[], xticks=range(0, TOP + 1, 1000), xticklabels=[f"{m:,}" for m in range(0, TOP + 1, 1000)])
key.tick_params(length=0, labelsize=9)
key.set_title("Meters above sea level", size=10, weight="bold", loc="left")
for s in key.spines.values():
    s.set(color="#CCCCCC", linewidth=0.6)
save(fig, "07_relief")
