"""Map 13. How high do people live? Settlement circles colored by elevation."""
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

from style import CLEAN, MUTED, load, national_map, save

EDGES = [500, 1000, 1500, 2000, 2500]
NAMES = ["Under 500 m", "500–999", "1,000–1,499", "1,500–1,999", "2,000–2,499", "2,500 or more"]
COLORS = ["#3F8F6B", "#A9C46C", "#E8BE4A", "#D9822B", "#A8431F", "#4E1F1A"]
PER_PERSON = 700 / 2_000_000  # same circle sizes as map 4
CITIES = [("Mexico City", -99.13, 19.43, 420, 190), ("Guadalajara", -103.35, 20.67, -420, -60),
          ("Monterrey", -100.31, 25.67, 330, 110), ("Tijuana", -117.0, 32.5, None, None),
          ("Toluca", -99.66, 19.29, -330, -430), ("Mérida", -89.62, 20.97, -260, 60),
          ("Puebla", -98.2, 19.04, 470, 60), ("León", -101.68, 21.12, -560, 130)]

places = load("localities", simplify=None).merge(pd.read_parquet(CLEAN / "locality_elevation.parquet"), on="loc_id")
places = places.dropna(subset=["elevation_m"]).sort_values("population", ascending=False)
states = load("states")
band = np.digitize(places.elevation_m, EDGES)
people = np.bincount(band, places.population, 6) / places.population.sum()
with rasterio.open(CLEAN / "elevation_1km.tif") as src:
    grid, crs = src.read(1), src.crs
land = np.bincount(np.digitize(grid[np.isfinite(grid)], EDGES), minlength=6) / np.isfinite(grid).sum()
print("people", people.round(3), "land", land.round(3))

high_people, high_land = people[4:].sum(), land[4:].sum()
fig, ax = national_map(
    f"{high_people:.0%} of Mexicans live above 2,000 meters, on {high_land:.0%} of the land",
    "Each circle is one locality, sized by its population and colored by its elevation.\n"
    "The high center of the country is crowded. The low coasts and the north have more room.",
    "Source: INEGI, census and Marco Geoestadístico, 2020; Copernicus DEM. © DLR e.V. 2010–2014 and © Airbus Defence and "
    "Space GmbH 2014–2018,\nprovided under COPERNICUS by the European Union and ESA; all rights reserved.", states)
states.plot(ax=ax, color="#F4F4F2", edgecolor="#B1B1B1", linewidth=0.5)
ax.scatter(places.geometry.x, places.geometry.y, s=places.population * PER_PERSON, color=[COLORS[b] for b in band],
           alpha=0.75, edgecolors="white", linewidths=[0.4 if p >= 15_000 else 0 for p in places.population],
           rasterized=True, clip_on=False)
ax.set_aspect("equal")
to_map = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
for name, lon, lat, dx, dy in CITIES:
    x, y = to_map.transform(lon, lat)
    if dx is None:
        ax.annotate(name, (x, y), (-16, 0), textcoords="offset points", size=9, ha="right", va="center")
        continue
    ax.annotate(name, (x, y), (x + dx * 1000, y + dy * 1000), size=9, va="center", ha="left" if dx > 0 else "right",
                arrowprops=dict(arrowstyle="-", color="#262626", lw=0.6))

# The key doubles as a chart: share of people and of land in each elevation band.
key = ax.inset_axes([0.70, 0.66, 0.30, 0.33])
key.set(xlim=(-0.17, 0.45), ylim=(-0.6, 7))
key.axis("off")
key.text(-0.17, 6.75, "Elevation", size=10, weight="bold", va="center")
key.text(0, 6.75, "Share of people", size=10, weight="bold", va="center")
key.text(0, 6.15, "Share of land (gray)", size=9, color=MUTED, va="center")
for i in range(6):
    key.text(-0.17, i, NAMES[i], size=8.5, va="center")
    for value, y, color, tone in [(people[i], i + 0.19, COLORS[i], "#262626"), (land[i], i - 0.19, "#CFCFCF", MUTED)]:
        key.barh(y, value, 0.34, color=color)
        key.text(value + 0.008, y, f"{value:.0%}" if value >= 0.01 else "<1%", size=8, va="center", color=tone)
save(fig, "13_people_by_elevation")
