"""Map 6. Where are the largest cities, and which metro areas cross state lines?"""
import geopandas as gpd
import matplotlib.patheffects as pe
import pandas as pd
import shapely
from matplotlib.patches import Rectangle
from pyproj import Transformer

import relief
from style import CLEAN, MUTED, PRIMARY, TEXT, load, national_map, save

FILL = dict(color=PRIMARY, alpha=0.62, linewidth=0)
STATES = {"05": "Coahuila", "09": "Mexico City", "10": "Durango", "11": "Guanajuato", "12": "Guerrero", "13": "Hidalgo",
          "14": "Jalisco", "15": "México", "16": "Michoacán", "18": "Nayarit", "21": "Puebla", "28": "Tamaulipas",
          "29": "Tlaxcala", "30": "Veracruz"}
SHORT = {"Juárez": "Ciudad Juárez", "La Laguna": "La Laguna (Torreón)"}
# name: x and y offset from the main city in points, alignment. The rest of the country, then the enlarged center.
MAIN = {"Tijuana": (-8, 0, "right"), "Mexicali": (9, 5, "left"), "Juárez": (7, 7, "left"), "Culiacán": (-14, -4, "right"),
        "Saltillo": (-6, -28, "center"), "Monterrey": (14, -16, "center"), "La Laguna": (-8, 27, "center"),
        "Guadalajara": (0, -17, "center"), "San Luis Potosí": (6, 17, "center"), "Aguascalientes": (-10, 4, "right"),
        "Mérida": (0, -16, "center"), "Tampico": (12, 2, "left"), "Puerto Vallarta": (-11, 30, "right"),
        "Lázaro Cárdenas": (-4, -17, "center")}
CENTER = {"Ciudad de México": (24, 60, "center"), "Puebla-Tlaxcala": (0, -22, "center"), "Toluca": (-9, 0, "right"),
          "León": (-7, 0, "right"), "Querétaro": (0, 21, "center"), "Cuernavaca": (-9, -4, "right"),
          "La Piedad-Pénjamo": (8, -30, "center"), "Moroleón-Uriangato": (9, 1, "left")}

states = load("states")
metros = gpd.read_parquet(CLEAN / "metros.parquet").sort_values("population", ascending=False).reset_index(drop=True)
# Municipal outlines leave slivers inside each metro, which would show as specks. Close them, but keep real holes.
def tidy(shape, reach=400, smallest_hole=5e6):
    parts = shapely.get_parts(shape.buffer(reach).buffer(-reach))
    return shapely.union_all([shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area > smallest_hole]) for p in parts])


before = metros.area.sum()
metros["geometry"] = metros.geometry.map(tidy)
print(f"closing slivers changed metro area by {metros.area.sum() / before - 1:+.2%}")
crossing = metros[metros.states > 1]
# Pin each label to the metro's most populous locality. The census splits Mexico City, so use its central borough.
places = load("localities", simplify=None)
places["muni_id"] = places.loc_id.str[:5]
places = places.merge(pd.read_parquet(CLEAN / "metro_members.parquet"), on="muni_id")
centers = places.sort_values("population", ascending=False).drop_duplicates("metro_id").set_index("metro_id").geometry.to_dict()
centers["09.1.01"] = places[places.loc_id == "090150001"].geometry.iloc[0]
# State lines only where two states meet, so the national border stays heavier and coasts stay clear.
# Use outer rings only: tiny gaps between states would otherwise count as national border and break the lines.
outline = shapely.union_all([part.exterior for part in shapely.get_parts(states.union_all())])
inner = gpd.GeoSeries([states.boundary.union_all().difference(outline.buffer(50))], crs=states.crs)

labeled = set(MAIN) | set(CENTER)
needed = set(metros[(metros.states > 1) | (metros.population >= 1_000_000)].name)
assert labeled == needed, labeled ^ needed
big, share = metros.iloc[0], metros.population[0] / states.population.sum()
print(crossing[["name", "population", "state_ids"]].to_string(), f"\nall metros: {metros.population.sum() / states.population.sum():.1%} of people")
assert len(crossing) == 8 and big.states == 3

fig, ax = national_map(
    f"Eight of Mexico's {len(metros)} metro areas cross state lines",
    f"The largest, around Mexico City, spans three states and holds {big.population / 1e6:.1f} million people, {share:.0%} of the country.\n"
    "Metro areas are made of whole municipalities, so some include a lot of open land.",
    "Source: SEDATU, CONAPO and INEGI, Metrópolis de México 2020; INEGI, 2020 census. Mexico City counts as a state. Labels show metro areas that cross\n"
    "state lines or have at least 1 million people. Relief: Copernicus DEM © DLR e.V. 2010–2014, © Airbus Defence and Space GmbH 2014–2018, provided\n"
    "under COPERNICUS by the European Union and ESA; all rights reserved. Outlines from INEGI and Natural Earth.", states, bottom=0.85)
rgb = relief.shaded()
halo = [pe.withStroke(linewidth=2.4, foreground="white", alpha=0.85)]


def draw(ax, labels, line):
    relief.draw(ax, rgb)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    metros.plot(ax=ax, zorder=3, **FILL)
    metros.boundary.plot(ax=ax, color="white", linewidth=line * 1.2, zorder=3.5)  # keep neighboring metros apart
    inner.plot(ax=ax, color="white", linewidth=line * 2.6, alpha=0.7, zorder=4)
    inner.plot(ax=ax, color="#4A4A4A", linewidth=line, zorder=4.1)
    relief.draw_border(ax, "#4A4A4A", 1.4, zorder=5)
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_aspect("equal")
    for m in metros[metros.name.isin(labels)].itertuples():
        dx, dy, ha = labels[m.name]
        point = centers[m.metro_id]
        ax.scatter(point.x, point.y, s=9, color=TEXT, edgecolor="white", linewidth=0.5, zorder=8)
        name = "Mexico City" if m.name == "Ciudad de México" else SHORT.get(m.name, m.name)
        common = dict(textcoords="offset points", ha=ha, path_effects=halo, zorder=9, annotation_clip=False)
        ax.annotate(name, (point.x, point.y), (dx, dy), size=8.5, weight="bold" if m.states > 1 else "medium",
                    va="bottom" if m.states > 1 else "center", **common)
        if m.states > 1:
            where = ", ".join(STATES[i] for i in m.state_ids.split(","))
            ax.annotate(where, (point.x, point.y), (dx, dy - 1), size=7.5, va="top", **common)


draw(ax, MAIN, 0.45)

# Close-up of the center, over the Pacific.
to_map = Transformer.from_crs("EPSG:4326", relief.crs, always_xy=True)
x0, y0 = to_map.transform(-102.75, 18.35)
x1, y1 = to_map.transform(-97.35, 21.4)
frame, wide = ax.get_position(), 0.345
tall = wide * frame.width * fig.get_figwidth() * (y1 - y0) / (x1 - x0) / (frame.height * fig.get_figheight())
inset = ax.inset_axes([0.012, 0.018, wide, tall], zorder=10)
inset.set(xlim=(x0, x1), ylim=(y0, y1))
draw(inset, CENTER, 0.6)
inset.set(xticks=[], yticks=[], xlabel="", ylabel="")
for s in inset.spines.values():
    s.set(color=MUTED, linewidth=0.8)
ax.text(0.012, 0.018 + tall + 0.012, "The center, enlarged", size=10, weight="bold", transform=ax.transAxes, zorder=10)
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor=TEXT, linewidth=0.8, zorder=8))

# Key and the ten largest, over the Gulf.
key = ax.inset_axes([0.69, 0.43, 0.295, 0.36], zorder=10)
key.set(xlim=(0, 10), ylim=(-0.6, 13.2))
key.axis("off")
key.add_patch(Rectangle((0, 12.4), 0.45, 0.6, **FILL))
key.text(0.7, 12.7, "Metro area", size=9, va="center")
key.text(0, 11.8, "Bold names", size=9, weight="bold", va="center")
key.text(2.45, 11.8, "cross a state line", size=9, va="center")
key.text(0, 10.5, "Ten largest, in millions of people", size=10, weight="bold", va="center")
for i, m in metros.head(10).iterrows():
    y, millions = 9.4 - i, m.population / 1e6
    key.text(0, y, "Mexico City" if i == 0 else SHORT.get(m["name"], m["name"]), size=8.5, va="center",
             weight="bold" if m.states > 1 else "normal")
    key.barh(y, millions * 0.215, 0.6, left=4.5, **FILL)
    key.text(4.5 + millions * 0.215 + 0.12, y, f"{millions:.1f}", size=8.5, va="center")
save(fig, "06_metro_areas")
