"""Map 4. Where do people live? One circle per locality, sized by population."""
import matplotlib.patheffects as pe

from style import MUTED, PRIMARY, load, national_map, save

PER_PERSON = 700 / 2_000_000  # circle area in square points
# locality name, state code: (label, side)
LABELS = {
    ("Tijuana", "02"): ("Tijuana", "left"), ("Mexicali", "02"): ("Mexicali", "right"),
    ("Hermosillo", "26"): ("Hermosillo", "right"), ("Juárez", "08"): ("Ciudad Juárez", "right"),
    ("Chihuahua", "08"): ("Chihuahua", "right"), ("Culiacán Rosales", "25"): ("Culiacán", "left"),
    ("Monterrey", "19"): ("Monterrey", "right"), ("Torreón", "05"): ("Torreón", "left"),
    ("Guadalajara", "14"): ("Guadalajara", "left"), ("León de los Aldama", "11"): ("León", "left"),
    ("San Luis Potosí", "24"): ("San Luis Potosí", "right"), ("Heroica Puebla de Zaragoza", "21"): ("Puebla", "right"),
    ("Acapulco de Juárez", "12"): ("Acapulco", "left"), ("Tuxtla Gutiérrez", "07"): ("Tuxtla Gutiérrez", "right"),
    ("Mérida", "31"): ("Mérida", "left"), ("Cancún", "23"): ("Cancún", "left"),
    ("Villahermosa", "27"): ("Villahermosa", "right"), ("Veracruz", "30"): ("Veracruz", "right"),
}
places, states = load("localities", simplify=None), load("states")
places = places.sort_values("population", ascending=False)
big = places[places.population >= 100_000]
fig, ax = national_map(
    f"Nearly half of Mexico lives in {len(big)} of its {len(places):,} settlements",
    "Each circle is one locality, sized by its population in 2020. The smallest are too small to see.\n"
    "The large cluster in the center is Mexico City and its suburbs, which the census counts in many pieces.",
    "Source: INEGI, census and Marco Geoestadístico, 2020.", states)
states.plot(ax=ax, color="#F4F4F2", edgecolor="#B1B1B1", linewidth=0.5)
ax.scatter(places.geometry.x, places.geometry.y, s=places.population * PER_PERSON, color=PRIMARY, alpha=0.55,
           edgecolors="white", linewidths=[0.4 if p >= 15_000 else 0 for p in places.population], rasterized=True, clip_on=False)
ax.set_aspect("equal")
halo = [pe.withStroke(linewidth=2.5, foreground="white")]
for (name, state), (label, side) in LABELS.items():
    match = places[(places.name == name) & (places.state_id == state)]
    assert len(match), f"No locality called {name}"
    p = match.iloc[0]
    gap = (p.population * PER_PERSON) ** 0.5 / 2 + 3
    ax.annotate(label, (p.geometry.x, p.geometry.y), (gap if side == "right" else -gap, 0), size=8.5,
                textcoords="offset points", ha="left" if side == "right" else "right", va="center", path_effects=halo)
cdmx = places[(places.name == "Cuauhtémoc") & (places.state_id == "09")].iloc[0].geometry
ax.annotate("Mexico City", (cdmx.x, cdmx.y), (cdmx.x + 420_000, cdmx.y + 170_000), size=10, weight="bold", va="center",
            arrowprops=dict(arrowstyle="-", color="#262626", lw=0.8))
key = ax.inset_axes([0.70, 0.84, 0.30, 0.14])
key.set(xlim=(0, 3), ylim=(0, 2))
key.axis("off")
key.text(0.1, 1.85, "People in the locality", size=10, weight="bold")
for x, n, label in [(0.4, 50_000, "50,000"), (1.3, 500_000, "500,000"), (2.35, 1_500_000, "1.5 million")]:
    key.scatter(x, 1.1, s=n * PER_PERSON, color=PRIMARY, alpha=0.55, edgecolors="white", linewidths=0.4)
    key.text(x, 0.3, label, size=9, ha="center", color=MUTED)
save(fig, "04_population")
