"""Map 8. Where are the main ranges, the central plateau and the volcanic belt?"""
import geopandas as gpd
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import xy

import relief
from style import CLEAN, load, national_map, save

# province: label in the key, color, how strongly to tint the relief
SHOWN = {
    "Sierra Madre Occidental": ("Sierra Madre Occidental", "#41978E", 0.62),
    "Sierra Madre Oriental": ("Sierra Madre Oriental", "#477FAD", 0.58),
    "Sierra Madre del Sur": ("Sierra Madre del Sur", "#8963A8", 0.52),
    "Eje Neovolcánico": ("Volcanic belt", "#C44E3D", 0.62),
    "Mesa del Centro": ("Plateau, southern part", "#D9A92B", 0.72),
    "Sierras y Llanuras del Norte": ("Plateau, northern part", "#E8CF86", 0.62),
}
# label, longitude, latitude, rotation
MAIN = [("Sierra Madre\nOccidental", -106.6, 26.1, -57), ("Sierra Madre\nOriental", -99.75, 23.7, -66),
        ("Sierra Madre del Sur", -99.3, 17.35, -20), ("Volcanic belt", -100.7, 19.65, -5),
        ("Southern\nplateau", -101.95, 23.35, 0), ("Northern\nplateau", -104.6, 27.9, 0)]
QUIET = [("Yucatán\nPeninsula", -89.2, 20.0, 0), ("Chiapas\nHighlands", -92.5, 16.65, 0), ("Baja California\nPeninsula", -116.7, 27.0, 0)]
WATER = [("Pacific Ocean", -111.5, 20.6), ("Gulf of Mexico", -94.2, 23.2)]

states = load("states")
units = gpd.read_parquet(CLEAN / "landforms.parquet")
provinces = units[units.unit_id != 99].dissolve("province", as_index=False)[["province", "geometry"]]
ids = rasterize(((g, i + 1) for i, g in enumerate(provinces.geometry)), out_shape=relief.elevation.shape, transform=relief.transform)
# The landform map is coarse (1:4,000,000) and its coast is off by a few kilometers. Give leftover land to the nearest province.
rows, cols = np.nonzero((ids == 0) & relief.inside)
xs, ys = xy(relief.transform, rows, cols)
points = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xs, ys), crs=units.crs)
near = points.sjoin_nearest(provinces, max_distance=30_000)
near = near[~near.index.duplicated()]
ids[rows[near.index], cols[near.index]] = near.index_right + 1

tint, strength, stats = np.zeros((*ids.shape, 3)), np.zeros(ids.shape), {}
for name, (_, color, amount) in SHOWN.items():
    here = (ids == provinces.index[provinces.province == name][0] + 1) & relief.inside
    tint[here], strength[here] = to_rgb(color), amount
    stats[name] = (here.sum() / relief.inside.sum(), relief.elevation[here].mean())
    print(f"{name}: {stats[name][0]:.1%} of land, average {stats[name][1]:,.0f} m")

fig, ax = national_map(
    "Two mountain ranges and a belt of volcanoes enclose a high plateau",
    f"The southern part of the plateau averages about {round(stats['Mesa del Centro'][1], -1):,.0f} meters. That is higher than the average for either range\n"
    "beside it. About a quarter of the land in those two ranges is below 1,000 meters. Almost none of the southern plateau is.",
    "Source: Landform regions from Cervantes-Zamora et al. (1990), Atlas Nacional de México, UNAM, via CONABIO; grouped into provinces by the author.\n"
    "Edges are approximate. Relief: Copernicus DEM © DLR e.V. 2010–2014, © Airbus Defence and Space GmbH 2014–2018, provided under "
    "COPERNICUS\nby the European Union and ESA; all rights reserved. Slopes are exaggerated. Outlines from INEGI and Natural Earth.", states, bottom=0.85)
relief.draw(ax, relief.shaded(tint, strength))

to_map = Transformer.from_crs("EPSG:4326", relief.crs, always_xy=True)
halo = [pe.withStroke(linewidth=2.2, foreground="white", alpha=0.7)]
common = dict(ha="center", va="center", linespacing=1.15, zorder=3)
for text, lon, lat, angle in MAIN:
    ax.text(*to_map.transform(lon, lat), text, size=9.5, weight="bold", rotation=angle, path_effects=halo, **common)
for text, lon, lat, angle in QUIET:
    ax.text(*to_map.transform(lon, lat), text, size=8.5, color="#555555", rotation=angle, path_effects=halo if "Baja" not in text else [], **common)
for text, lon, lat in WATER:
    ax.text(*to_map.transform(lon, lat), text, size=9.5, style="italic", color=relief.SEA_TEXT, **common)

key = ax.inset_axes([0.03, 0.04, 0.36, 0.25])
key.set(xlim=(0, 10), ylim=(-0.6, 7.2))
key.axis("off")
key.text(6.9, 6.35, "Share of\nland", size=8.5, weight="bold", ha="right", va="center", linespacing=1.15)
key.text(9.3, 6.35, "Average\nelevation", size=8.5, weight="bold", ha="right", va="center", linespacing=1.15)
for row, (name, (label, color, amount)) in zip(range(5, -1, -1), SHOWN.items()):
    share, height = stats[name]
    swatch = np.array(to_rgb(color)) * amount + np.array(to_rgb("#ECECEB")) * (1 - amount)
    key.add_patch(Rectangle((0, row - 0.3), 0.6, 0.6, fc=swatch, ec="none"))
    key.text(0.85, row, label, size=9, va="center")
    key.text(6.9, row, f"{share:.0%}", size=9, ha="right", va="center")
    key.text(9.3, row, f"{round(height, -1):,.0f} m", size=9, ha="right", va="center")
save(fig, "08_ranges_plateau_belt")
