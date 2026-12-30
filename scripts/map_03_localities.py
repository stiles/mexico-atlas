"""Map 3. Where are the settlements? One dot for each locality in the 2020 census."""
from style import PRIMARY, load, national_map, save

places, states = load("localities", simplify=None), load("states")
small = (places.population < 100).mean()
big = places[places.population >= 100_000]
big_share = big.population.sum() / states.population.sum()
fig, ax = national_map(
    f"Mexico as {len(places):,} settlements",
    "Each dot is one locality: any named place where people live, from a single house to a big city.\n"
    f"{small:.0%} of the dots are places with fewer than 100 people. Just {len(big)} dots hold {big_share:.0%} of the population.",
    "Source: INEGI, census and Marco Geoestadístico, 2020. Dots show where settlements are, not how many people "
    "live there.", states)
states.plot(ax=ax, color="#F4F4F2", edgecolor="#B1B1B1", linewidth=0.5)
ax.scatter(places.geometry.x, places.geometry.y, s=0.35, color=PRIMARY, alpha=0.55, linewidths=0, rasterized=True)
ax.set_aspect("equal")
save(fig, "03_localities")
