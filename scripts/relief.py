"""The light gray relief of map 7d, as a background for other maps, and the land border for every relief map."""
import geopandas as gpd
import numpy as np
import rasterio
import shapely
from matplotlib.colors import LightSource, LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle
from rasterio.fill import fillnodata
from shapely.geometry import box

from download_neighbors import PATH
from style import CLEAN, load

SEA, AROUND, SHADOW, SEA_TEXT = "#D3D7D9", "#E9E9E8", "#2B2E33", "#7C858B"
BORDER = "#7D8286"
TINTS = [(0, "#F3F3F2"), (1000, "#ECECEB"), (2000, "#E1E1E0"), (3000, "#D3D3D2"), (5000, "#BDBDBC")]

with rasterio.open(CLEAN / "elevation_1km.tif") as src:
    elevation, bounds, crs, transform = src.read(1), src.bounds, src.crs, src.transform
inside = np.isfinite(elevation)


def shaded(tint=None, strength=None):
    """Relief as an RGB grid. `tint` (RGB per cell) and `strength` (0 to 1 per cell) color the land under the shading."""
    height = fillnodata(np.where(inside, elevation, 0).astype("float32"), mask=inside.astype("uint8"), max_search_distance=12)
    lit = sum(w * LightSource(az, 45).hillshade(height, vert_exag=9, dx=1000, dy=1000, fraction=1) for az, w in [(315, .8), (20, .2)])
    relief = lit - np.median(lit[inside])
    top = TINTS[-1][0]
    rgb = LinearSegmentedColormap.from_list("gray", [(m / top, c) for m, c in TINTS])(np.clip(height / top, 0, 1))[..., :3]
    if tint is not None:
        rgb = rgb * (1 - strength[..., None]) + tint * strength[..., None]
    for color, amount in [(SHADOW, np.clip(-relief * 0.9, 0, 0.6)), ("#FFFFFF", np.clip(relief * 0.7, 0, 0.5))]:
        rgb = rgb * (1 - amount[..., None]) + np.array(to_rgb(color)) * amount[..., None]
    return rgb


def draw_border(ax, color=BORDER, width=1.1, zorder=2):
    """Line where Mexico meets the US, Guatemala and Belize. Coasts get no line."""
    area = (-125, 8, -80, 40)
    around = gpd.read_file(PATH, columns=["ADMIN"], bbox=area)
    around = around[around.ADMIN.isin(["United States of America", "Guatemala", "Belize"])].clip(box(*area)).to_crs(crs)
    # INEGI's outline matches the relief. Natural Earth's differs by a few kilometers, so it only picks out the land border.
    outline = load("states").union_all().boundary
    # INEGI's outline includes Chetumal Bay, so Belize needs a wider reach to carry the line across it.
    reach = around.buffer(around.ADMIN.map({"Belize": 12_000}).fillna(5000)).union_all()
    lines = shapely.get_parts(shapely.line_merge(outline.intersection(reach)))
    lines = [line for line in lines if line.length > 100_000]  # drop scraps of coast
    gpd.GeoSeries(lines, crs=crs).plot(ax=ax, color=color, linewidth=width, capstyle="round", joinstyle="round", zorder=zorder)


def draw(ax, rgb):
    """Sea, neighboring countries, the relief, then the land border."""
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, color=SEA, lw=0, zorder=0))
    area = (-125, 8, -80, 40)
    neighbors = gpd.read_file(PATH, columns=["ADMIN"], bbox=area)
    neighbors = neighbors[neighbors.ADMIN != "Mexico"].clip(box(*area)).to_crs(crs)
    neighbors.buffer(3000).plot(ax=ax, color=AROUND, zorder=0.5)
    ax.imshow(np.dstack([rgb, inside.astype(float)]), extent=(bounds.left, bounds.right, bounds.bottom, bounds.top),
              interpolation="lanczos", zorder=1)
    draw_border(ax)
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_aspect("equal")
