"""Map 5. How crowded is each municipality?"""
from matplotlib.patches import Rectangle

from style import LAGOON, load, national_map, save

BREAKS = [10, 50, 150, 500, 2000]  # people per square kilometre
munis, states = load("municipalities"), load("states")
density = munis.population / munis.area_km2
groups = density.apply(lambda d: sum(d >= b for b in BREAKS))
half = munis.assign(d=density).sort_values("d", ascending=False)
half = half[half.population.cumsum() <= munis.population.sum() / 2]
print(f"densest half of people: {half.area_km2.sum() / munis.area_km2.sum():.1%} of land;", (groups == 0).sum())
fig, ax = national_map(
    f"Half of Mexico's people live on {half.area_km2.sum() / munis.area_km2.sum():.1%} of its land",
    f"People per square kilometer in each municipality, 2020. The national average is "
    f"{munis.population.sum() / munis.area_km2.sum():.0f}.\nLarge municipalities can look empty even when they contain a big city.",
    "Source: INEGI, census and Marco Geoestadístico, 2020. The land share counts whole municipalities, from most to "
    "least dense.", states)
munis.plot(ax=ax, color=[LAGOON[g] for g in groups], edgecolor="white", linewidth=0.1)
states.boundary.plot(ax=ax, color="white", linewidth=0.9)
ax.set_aspect("equal")
key = ax.inset_axes([0.60, 0.88, 0.40, 0.10])
key.set(xlim=(0, 6), ylim=(0, 2))
key.axis("off")
key.text(0, 1.75, "People per square kilometer", size=10, weight="bold")
for i, label in enumerate(["Under 10", "10–49", "50–149", "150–499", "500–1,999", "2,000+"]):
    key.add_patch(Rectangle((i, 0.95), 1, 0.55, fc=LAGOON[i], ec="#CCCCCC", lw=0.6))
    key.text(i + 0.5, 0.65, label, size=8, ha="center", va="top")
save(fig, "05_population_density")
