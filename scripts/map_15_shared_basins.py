"""Map 15. Which big cities share a river basin?"""
import geopandas as gpd
import matplotlib.patheffects as pe
import pandas as pd
from matplotlib.patches import Rectangle
from pyproj import Transformer

import relief
from style import CLEAN, PRIMARY, TEXT, load, national_map, save, tidy

FILL = dict(color=PRIMARY, alpha=0.6, linewidth=0)
# NEXT_SINK code: basin. HydroBASINS splits the Valley of Mexico into two closed basins that sit side by side.
BASINS = {7080073910: "Valley of Mexico", 7080074990: "Valley of Mexico", 7080006390: "Lerma-Santiago",
          7080049270: "Río Bravo", 7080005410: "Balsas"}
# basin label: longitude, latitude, rotation
NAMES = {"Lerma-Santiago": (-103.6, 22.65, 0), "Río Bravo": (-101.3, 27.6, 0), "Balsas": (-101.35, 18.75, 0)}
# metro: label, x and y offset in points, alignment. Every metro with at least 1 million people.
CITIES = {"Ciudad de México": ("Mexico City", 6, 9, "left"), "Monterrey": ("Monterrey", 8, 0, "left"), "Guadalajara": ("Guadalajara", -8, 0, "right"),
          "Puebla-Tlaxcala": ("Puebla", 8, -2, "left"), "Toluca": ("Toluca", -7, 2, "right"), "Tijuana": ("Tijuana", -8, 0, "right"),
          "León": ("León", -7, 2, "right"), "Querétaro": ("Querétaro", 0, 10, "center"), "Juárez": ("Ciudad Juárez", 7, 7, "left"),
          "La Laguna": ("Torreón", -7, 0, "right"), "Mérida": ("Mérida", 0, -11, "center"), "San Luis Potosí": ("San Luis Potosí", 8, 2, "left"),
          "Aguascalientes": ("Aguascalientes", -7, -3, "right"), "Cuernavaca": ("Cuernavaca", 4, -10, "left"), "Mexicali": ("Mexicali", 9, 5, "left"),
          "Saltillo": ("Saltillo", -4, -11, "center"), "Culiacán": ("Culiacán", -8, -2, "right")}

states = load("states")
pieces = gpd.read_parquet(CLEAN / "basins.parquet")
places = load("localities", simplify=None)
places["muni_id"] = places.loc_id.str[:5]
places = places.merge(pd.read_parquet(CLEAN / "metro_members.parquet"), on="muni_id", how="left")
places = gpd.sjoin(places, pieces[["NEXT_SINK", "geometry"]], how="left", predicate="within").drop_duplicates("loc_id")
places["basin"] = places.NEXT_SINK.map(BASINS)
total = states.population.sum()
people = places.groupby("basin").population.sum().sort_values(ascending=False)
pieces["basin"] = pieces.NEXT_SINK.map(BASINS)
land = pieces.groupby("basin").area_km2.sum()

# Put each metro in the basin where most of its people live.
metros = gpd.read_parquet(CLEAN / "metros.parquet").set_index("metro_id")
home = places[places.metro_id.notna()].fillna({"basin": "other"}).groupby(["metro_id", "basin"]).population.sum().reset_index()
home = home.sort_values("population").drop_duplicates("metro_id", keep="last").set_index("metro_id")
metros["basin"], metros["share"] = home.basin, home.population / metros.population
big = metros[metros.population >= 1_000_000]
inside = big[big.basin != "other"]
centers = places.sort_values("population", ascending=False).drop_duplicates("metro_id").set_index("metro_id").geometry.to_dict()
centers["09.1.01"] = places[places.loc_id == "090150001"].geometry.iloc[0]
print(people.to_string(), f"\n{people.sum() / total:.1%} of people, {land.sum() / pieces.area_km2.sum():.1%} of land,",
      f"{places[places.NEXT_SINK.isna()].population.sum():,} people outside every basin shape")
print(big[["name", "basin", "share"]].to_string())
shared = big[big.basin == "Lerma-Santiago"]
assert set(big.name) == set(CITIES) and people.sum() / total > 0.5
assert (len(inside), len(big), len(shared)) == (11, 17, 5)

fig, ax = national_map(
    "More than half of Mexicans live in just four basins",
    f"The four hold {people.sum() / total:.0%} of the people on {land.sum() / pieces.area_km2.sum():.0%} of the land. Rain that falls anywhere in a basin runs toward the same low point.\n"
    "Five metro areas of at least 1 million people share one of them, the Lerma-Santiago.",
    "Source: HydroBASINS and HydroRIVERS (HydroSHEDS); INEGI, 2020 census; SEDATU, CONAPO and INEGI, Metrópolis de México 2020. Basins follow the shape\n"
    "of the land, not canals or tunnels. Río Bravo is the Mexican side only. Relief: Copernicus DEM © DLR e.V. 2010–2014, © Airbus Defence and Space GmbH\n"
    "2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Outlines from INEGI and Natural Earth.", states, bottom=0.85)
relief.draw(ax, relief.shaded())
xlim, ylim = ax.get_xlim(), ax.get_ylim()
four = pieces[pieces.basin.notna()].dissolve("basin")
four["geometry"] = four.geometry.map(tidy)
rest = pieces[pieces.basin.isna()].dissolve("NEXT_SINK", aggfunc={"area_km2": "sum"})
rest = rest[rest.area_km2 > 5000]
rest.geometry.map(tidy).boundary.plot(ax=ax, color="#8A8A8A", linewidth=0.35, zorder=2.5)
four.plot(ax=ax, zorder=3, **FILL)
rivers = gpd.read_parquet(CLEAN / "rivers.parquet").query("flow_m3s > 5")
rivers = rivers[rivers.intersects(four.union_all())]
rivers.plot(ax=ax, color="white", linewidth=(rivers.flow_m3s ** 0.4 * 0.16).clip(0.3, 1.8), alpha=0.75, zorder=3.4)
four.boundary.plot(ax=ax, color="white", linewidth=1.3, zorder=3.6)
relief.draw_border(ax, "#4A4A4A", 1.4, zorder=5)
ax.set(xlim=xlim, ylim=ylim)
ax.set_aspect("equal")

halo = [pe.withStroke(linewidth=2.4, foreground="white", alpha=0.85)]
to_map = Transformer.from_crs("EPSG:4326", relief.crs, always_xy=True)
for m in metros[metros.population >= 500_000].itertuples():
    point = centers[m.Index]
    ax.scatter(point.x, point.y, s=15 if m.population >= 1_000_000 else 6, color=TEXT, edgecolor="white", linewidth=0.5, zorder=8)
    if m.name in CITIES:
        text, dx, dy, ha = CITIES[m.name]
        ax.annotate(text, (point.x, point.y), (dx, dy), textcoords="offset points", size=8.5, weight="medium", ha=ha, va="center",
                    path_effects=halo, zorder=9, annotation_clip=False)
for name, (lon, lat, angle) in NAMES.items():
    ax.text(*to_map.transform(lon, lat), name, size=11, weight="bold", rotation=angle, ha="center", va="center", path_effects=halo, zorder=9)
start, end = to_map.transform(-98.6, 19.98), to_map.transform(-96.0, 21.3)
ax.annotate("Valley of Mexico", start, end, size=11, weight="bold", ha="left", va="center", path_effects=halo, zorder=9,
            arrowprops=dict(arrowstyle="-", color=TEXT, lw=0.8, shrinkB=0, relpos=(0, 0.5)))
ax.annotate("A closed basin, with no\nnatural way out to the sea", end, (0, -10), textcoords="offset points", size=8.5, ha="left", va="top",
            linespacing=1.25, path_effects=halo, zorder=9)

key = ax.inset_axes([0.69, 0.50, 0.295, 0.25], zorder=10)
key.set(xlim=(0, 10), ylim=(-0.6, 8.2))
key.axis("off")
key.add_patch(Rectangle((0, 7.4), 0.45, 0.6, **FILL))
key.text(0.7, 7.7, "The four basins with the most people", size=9, va="center")
key.scatter([0.1, 0.42], [6.75, 6.75], s=[15, 6], color=TEXT, edgecolor="white", linewidth=0.5)
key.text(0.7, 6.75, "Metro area: 1 million or more; 500,000 or more", size=9, va="center")
key.text(0, 5.2, "People in each basin, in millions", size=10, weight="bold", va="center")
for i, (name, n) in enumerate(people.items()):
    y, millions = 4 - i, n / 1e6
    key.text(0, y, name, size=9, va="center")
    key.barh(y, millions * 0.2, 0.6, left=3.7, **FILL)
    key.text(3.7 + millions * 0.2 + 0.12, y, f"{millions:.1f}", size=9, va="center")
save(fig, "15_shared_basins")
