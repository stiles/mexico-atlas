"""Shared look for the atlas maps."""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import shapely
from matplotlib import font_manager

ROOT = Path(__file__).parents[1]
CLEAN, MAPS = ROOT / "data/clean", ROOT / "maps"
TEXT, MUTED, PRIMARY, BACKGROUND = "#262626", "#666666", "#11605E", "#FEFEFE"
LAGOON = ["#E2F0ED", "#B5D9D3", "#7FBDB4", "#41978E", "#11605E", "#083B3C"]

# Inter Display comes as separate weights. Matplotlib cannot get bold from the variable Inter font.
names = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "font.family": next(n for n in ("Inter Display", "Inter", "DejaVu Sans") if n in names),
    "text.color": TEXT, "figure.facecolor": BACKGROUND, "savefig.facecolor": BACKGROUND,
})


def load(name, simplify=400):
    """Read a clean layer. Simplify shared borders together so no gaps open up."""
    gdf = gpd.read_parquet(CLEAN / f"{name}.parquet")
    if simplify:
        gdf["geometry"] = shapely.coverage_simplify(gdf.geometry.values, simplify)
    return gdf


def tidy(shape, reach=400, smallest_hole=5e6):
    """Close slivers left where joined shapes do not quite meet. Keep real holes."""
    parts = shapely.get_parts(shape.buffer(reach).buffer(-reach))
    return shapely.union_all([shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area > smallest_hole]) for p in parts])


def national_map(title, dek, source, states, bottom=0.65):
    """An 11-inch figure sized to the country, with title, dek and source in place. Raise `bottom` for a longer source."""
    x0, y0, x1, y1 = states.total_bounds
    pad = 40_000
    width, side, top = 11, 0.4, 1.4
    map_w = width - 2 * side
    map_h = map_w * (y1 - y0 + 2 * pad) / (x1 - x0 + 2 * pad)
    height = map_h + top + bottom
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([side / width, bottom / height, map_w / width, map_h / height])
    ax.set(xlim=(x0 - pad, x1 + pad), ylim=(y0 - pad, y1 + pad))
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(side / width, 1 - 0.38 / height, title, size=18, weight="bold", va="top")
    fig.text(side / width, 1 - 0.78 / height, dek, size=12, va="top", linespacing=1.35)
    fig.text(side / width, 0.2 / height, source, size=9, color=MUTED, va="bottom", linespacing=1.4)
    return fig, ax


def save(fig, name):
    MAPS.mkdir(exist_ok=True)
    fig.savefig(MAPS / f"{name}.png", dpi=300)
    print(f"saved maps/{name}.png")
