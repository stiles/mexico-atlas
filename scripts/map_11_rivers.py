"""Map 11. What are the main rivers, lakes and reservoirs?"""
import geopandas as gpd
import matplotlib.patheffects as pe
from pyproj import Transformer

from style import CLEAN, load, national_map, save

RIVER, LAKE, DAM = "#508FBC", "#193D5C", "#D08038"
# name, longitude, latitude, horizontal alignment
RIVERS = [("Río Bravo\n(Rio Grande)", -102.9, 30.45, "left"), ("Conchos", -105.0, 28.35, "left"),
          ("Yaqui", -109.65, 28.75, "right"), ("Fuerte", -108.75, 26.45, "left"), ("Nazas", -104.6, 25.55, "left"),
          ("Santiago", -104.3, 21.55, "left"), ("Lerma", -101.5, 20.45, "left"), ("Balsas", -100.6, 18.55, "left"),
          ("Pánuco", -98.0, 22.35, "left"), ("Papaloapan", -95.75, 18.75, "left"),
          ("Coatzacoalcos", -94.9, 17.25, "right"), ("Grijalva", -93.5, 17.25, "right"),
          ("Usumacinta", -91.2, 17.75, "left"), ("Colorado", -114.75, 32.05, "left")]
LAKES = [("Lake Chapala", -103.05, 20.25, -430, -210), ("Laguna Madre", -97.5, 24.8, 130, 60),
         ("Infiernillo\nreservoir", -101.9, 18.6, -330, -190), ("La Angostura\nreservoir", -92.6, 16.15, 130, -190)]
states = load("states")
rivers = gpd.read_parquet(CLEAN / "rivers.parquet").query("flow_m3s > 3").sort_values("flow_m3s")
lakes = gpd.read_parquet(CLEAN / "lakes.parquet")
dams = lakes.featurecla.eq("Reservoir") | lakes.name.fillna("").str.startswith("Presa")
fig, ax = national_map(
    "Mexico's biggest rivers are in the south",
    "Thicker lines carry more water. Flow is a modeled long-term natural average, so rivers that are dammed or used up\n"
    "before the sea, such as the Colorado, look bigger here than they are.",
    "Source: HydroRIVERS (HydroSHEDS); Natural Earth, larger lakes and reservoirs only; outline from INEGI. Rivers drawn in "
    "the Yucatán Peninsula\nare mostly an artifact of the model: water there moves underground.", states)
states.plot(ax=ax, color="#F4F4F2", edgecolor="#D5D5D5", linewidth=0.5)
rivers.plot(ax=ax, color=RIVER, linewidth=(rivers.flow_m3s ** 0.5 * 0.085).clip(0.2, 5), capstyle="round")
lakes[~dams].plot(ax=ax, color=LAKE, edgecolor=LAKE, linewidth=0.5, zorder=3)
lakes[dams].plot(ax=ax, color=DAM, edgecolor=DAM, linewidth=0.5, zorder=3)
ax.set_aspect("equal")
halo = [pe.withStroke(linewidth=2.5, foreground="white")]
to_map = Transformer.from_crs("EPSG:4326", states.crs, always_xy=True)
for name, lon, lat, align in RIVERS:
    ax.text(*to_map.transform(lon, lat), name, size=9, style="italic", color="#30658F", ha=align, va="center",
            path_effects=halo, zorder=5, linespacing=1.1)
for name, lon, lat, dx, dy in LAKES:
    x, y = to_map.transform(lon, lat)
    ax.annotate(name, (x, y), (x + dx * 1000, y + dy * 1000), size=9, ha="left" if dx > 0 else "right", va="center",
                arrowprops=dict(arrowstyle="-", color="#262626", lw=0.6), zorder=5)
key = ax.inset_axes([0.72, 0.76, 0.28, 0.22])
key.set(xlim=(0, 10), ylim=(-0.5, 5.6))
key.axis("off")
key.text(0, 5.3, "Average flow, cubic meters per second", size=9.5, weight="bold", va="center")
for i, flow in enumerate([2000, 500, 50]):
    key.plot([0, 1.6], [4.2 - i] * 2, color=RIVER, lw=min(flow ** 0.5 * 0.085, 5), solid_capstyle="round")
    key.text(2.1, 4.2 - i, f"{flow:,}", size=9, va="center")
for i, (color, text) in enumerate([(LAKE, "Lake or lagoon"), (DAM, "Reservoir behind a dam")]):
    key.scatter(0.8, 1.0 - i, s=45, marker="s", color=color)
    key.text(2.1, 1.0 - i, text, size=9, va="center")
print("largest flows:", rivers.nlargest(400, "flow_m3s").groupby("MAIN_RIV").flow_m3s.max().nlargest(6).to_dict())
save(fig, "11_rivers_lakes")
