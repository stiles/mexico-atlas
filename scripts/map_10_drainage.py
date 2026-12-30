"""Map 10. Where does the water go? Basins colored by where they drain."""
import geopandas as gpd
from matplotlib.patches import Rectangle

from style import CLEAN, load, national_map, save

COLORS = {"Pacific": "#477FAD", "Gulf of Mexico": "#41978E", "Caribbean": "#8963A8", "Inland": "#D9A441"}
NAMES = {"Pacific": "Pacific, including the\nGulf of California", "Inland": "Nowhere: it stays inland"}
states = load("states")
basins = gpd.read_parquet(CLEAN / "basins.parquet")
rivers = gpd.read_parquet(CLEAN / "rivers.parquet").query("flow_m3s > 5")
share = basins.groupby("drains_to").area_km2.sum() / basins.area_km2.sum()
print(share.round(3).to_dict())
fig, ax = national_map(
    "About a fifth of Mexico drains to no sea at all",
    "Land colored by where rain would end up if it ran downhill. In the closed basins of the north, it collects in low\n"
    "spots and dries up. White lines are the larger rivers.",
    "Source: HydroBASINS and HydroRIVERS (HydroSHEDS); outline from INEGI. Based on the shape of the land, not on canals or "
    "tunnels. In the\nYucatán Peninsula most water sinks into limestone and moves underground, so surface basins there "
    "mean little.", states)
for name, color in COLORS.items():
    part = basins[basins.drains_to == name]
    part.plot(ax=ax, color=color, edgecolor=color, linewidth=0.3)
rivers.plot(ax=ax, color="white", linewidth=(rivers.flow_m3s ** 0.4 * 0.16).clip(0.25, 2.2), alpha=0.85)
outline = states.geometry.buffer(500).union_all().buffer(-500)  # closes hairline gaps between states
gpd.GeoSeries([outline]).boundary.plot(ax=ax, color="#666666", linewidth=0.4)
ax.set_aspect("equal")
key = ax.inset_axes([0.68, 0.64, 0.32, 0.34])
key.set(xlim=(0, 10), ylim=(-0.5, 4.6))
key.axis("off")
key.text(0, 4.3, "Where the land drains", size=10, weight="bold", va="center")
for i, name in enumerate(share.sort_values().index):
    key.add_patch(Rectangle((0, i - 0.25), 0.9, 0.5, fc=COLORS[name], ec="none"))
    key.text(1.2, i, f"{share[name]:.0%}", size=11, weight="bold", va="center")
    key.text(3.0, i, NAMES.get(name, name), size=9.5, va="center", linespacing=1.25)
save(fig, "10_where_water_goes")
