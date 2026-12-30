"""Maps 7a to 7d. The country in relief again, in a quieter web-map style with four color schemes.

Draw them all, or name the ones you want: python scripts/map_07_variants.py 7a 7d
To try new colors, edit a scheme below. Each tint is (meters, color).
"""
import sys

import geopandas as gpd
import matplotlib.patheffects as pe
import numpy as np
import rasterio
from matplotlib.colors import LightSource, LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle
from pyproj import Transformer
from rasterio.fill import fillnodata
from shapely.geometry import box

from download_neighbors import PATH
from relief import draw_border
from style import CLEAN, load, national_map, save

TOP = 5000
SCHEMES = {
    "7a": dict(file="07a_relief_soft", note="Soft greens, sand and stone",
               tints=[(0, "#D3E3CB"), (400, "#E3EAD0"), (1000, "#F2ECD6"), (1800, "#EADBC0"), (2600, "#D9C4AC"),
                      (3500, "#CBBDB3"), (5000, "#FFFFFF")],
               sea="#C4DCE8", around="#ECEBE6", shadow="#4B4A5E", light="#FFFFFF", dark=0.85, bright=0.5,
               text="#4A4A46", sea_text="#5F8BA3", border="#85837A", halo="#FFFFFF"),
    "7b": dict(file="07b_relief_night", note="Dark, with the high ground glowing",
               tints=[(0, "#16282F"), (400, "#1B3840"), (1000, "#235159"), (1800, "#357476"), (2600, "#6A9F8D"),
                      (3500, "#B9CBA0"), (5000, "#FFF6D6")],
               sea="#0C151B", around="#1A2227", shadow="#03080B", light="#D8F5EC", dark=1.0, bright=0.35,
               text="#E8EFEC", sea_text="#5F7F8C", border="#9DB4B6", halo="#0C151B"),
    "7c": dict(file="07c_relief_desert", note="Cream through clay to plum",
               tints=[(0, "#FAF1E1"), (400, "#F7E2C6"), (1000, "#F0C8A0"), (1800, "#DE9F7B"), (2600, "#BC7168"),
                      (3500, "#875061"), (5000, "#4A2F4F")],
               sea="#DDE5E7", around="#F1EEE9", shadow="#4A2440", light="#FFFFFF", dark=0.75, bright=0.4,
               text="#4A3338", sea_text="#7F949B", border="#8C6A70", halo="#FFF8EE"),
    "7d": dict(file="07d_relief_gray", note="Grayscale, mostly shading",
               tints=[(0, "#F3F3F2"), (1000, "#ECECEB"), (2000, "#E1E1E0"), (3000, "#D3D3D2"), (5000, "#BDBDBC")],
               sea="#D3D7D9", around="#E9E9E8", shadow="#2B2E33", light="#FFFFFF", dark=0.9, bright=0.7,
               text="#505050", sea_text="#8A9297", border="#7D8286", halo="#FFFFFF"),
}
# label, longitude, latitude, rotation
LAND = [("Sierra Madre Occidental", -106.4, 25.9, -57), ("Sierra Madre Oriental", -100.0, 24.3, -62),
        ("Sierra Madre del Sur", -99.6, 17.35, -20), ("Central Plateau", -102.7, 24.4, 0), ("Volcanic Belt", -100.9, 19.55, -5),
        ("Yucatán\nPeninsula", -89.2, 20.0, 0), ("Chiapas\nHighlands", -92.5, 16.65, 0)]
SEA = [("Pacific Ocean", -111.5, 20.6, 0), ("Gulf of Mexico", -93.4, 23.6, 0), ("Gulf of California", -110.05, 25.75, -50)]
AROUND = [("United States", -101.6, 31.6, 0), ("Guatemala", -90.4, 15.3, 0)]

states = load("states")
with rasterio.open(CLEAN / "elevation_1km.tif") as src:
    grid, b, crs = src.read(1), src.bounds, src.crs
inside = np.isfinite(grid)
# Carry heights a little past the border, so the edge has no false cliff or lowland-colored rim.
height = fillnodata(np.where(inside, grid, 0).astype("float32"), mask=inside.astype("uint8"), max_search_distance=12)
# The sun comes mainly from the northwest. A weaker second light keeps some shape in the shadows.
lit = sum(w * LightSource(az, 45).hillshade(height, vert_exag=9, dx=1000, dy=1000, fraction=1) for az, w in [(315, .8), (20, .2)])
relief = lit - np.median(lit[inside])  # below zero is shadow, above zero is light
to_map = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
neighbors = gpd.read_file(PATH, columns=["ADMIN"], bbox=(-125, 8, -80, 40))
neighbors = neighbors[neighbors.ADMIN != "Mexico"].clip(box(-125, 8, -80, 40)).to_crs(crs)
neighbors["geometry"] = neighbors.buffer(3000)  # tuck under Mexico, so no sea shows along the border


def draw(scheme):
    c = SCHEMES[scheme]
    cmap = LinearSegmentedColormap.from_list(scheme, [(m / TOP, color) for m, color in c["tints"]])
    rgb = cmap(np.clip(height / TOP, 0, 1))[..., :3]
    for color, amount in [(c["shadow"], np.clip(-relief * c["dark"], 0, 0.6)), (c["light"], np.clip(relief * c["bright"], 0, 0.5))]:
        rgb = rgb * (1 - amount[..., None]) + np.array(to_rgb(color)) * amount[..., None]

    fig, ax = national_map(
        "Just over half of Mexico is above 1,000 meters", f"{c['note']}. Slopes are exaggerated.",
        "Source: Copernicus DEM, 90 m, averaged to 1 km. © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, "
        "provided under COPERNICUS\nby the European Union and ESA; all rights reserved. Outlines from INEGI and Natural Earth.", states)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, color=c["sea"], lw=0, zorder=0))
    neighbors.plot(ax=ax, color=c["around"], zorder=0.5)
    ax.imshow(np.dstack([rgb, inside.astype(float)]), extent=(b.left, b.right, b.bottom, b.top), interpolation="lanczos", zorder=1)
    draw_border(ax, c["border"])
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_aspect("equal")

    halo = [pe.withStroke(linewidth=2, foreground=c["halo"], alpha=0.55)]
    for places, color, size, style in [(LAND, c["text"], 8.5, "normal"), (SEA, c["sea_text"], 9.5, "italic"), (AROUND, c["sea_text"], 9.5, "normal")]:
        for text, lon, lat, angle in places:
            ax.text(*to_map.transform(lon, lat), text, size=size, style=style, color=color, rotation=angle, weight="medium",
                    ha="center", va="center", linespacing=1.2, zorder=3, path_effects=halo if places is LAND else [])

    key = ax.inset_axes([0.03, 0.075, 0.24, 0.02])
    key.imshow(np.linspace(0, 1, 500)[None], cmap=cmap, aspect="auto", extent=(0, TOP, 0, 1))
    key.set(yticks=[], xticks=[0, 1000, 2000, 3000, 4000, 5000], xticklabels=["0", "1,000", "2,000", "3,000", "4,000", "5,000"])
    key.tick_params(length=0, labelsize=8, labelcolor=c["text"])
    key.set_title("Meters above sea level", size=9, weight="bold", loc="left", color=c["text"])
    for s in key.spines.values():
        s.set_visible(False)
    save(fig, c["file"])


for scheme in sys.argv[1:] or SCHEMES:
    draw(scheme)
