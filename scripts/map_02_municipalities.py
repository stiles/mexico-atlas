"""Map 2. How does municipality size change across the country? Outlines only, so nothing looks like population."""
from style import PRIMARY, load, national_map, save

munis, states = load("municipalities"), load("states")
count = munis.groupby("state_id").size()
area = states.set_index("state_id").area
fig, ax = national_map(
    f"Oaxaca has {count['20']} municipalities. Baja California Sur has {count['03']}.",
    f"Each outline is one of Mexico's {len(munis):,} municipalities, the closest thing to a US county.\n"
    f"The two states are not so different in size: Baja California Sur has {area['03'] / area['20']:.0%} of Oaxaca's area.",
    "Source: INEGI, Marco Geoestadístico, 2020. Includes Mexico City's 16 territorial divisions.", states)
munis.plot(ax=ax, color="#F4F4F2", edgecolor=PRIMARY, linewidth=0.2)
states.boundary.plot(ax=ax, color="#262626", linewidth=0.7)
ax.set_aspect("equal")
for code, text, dx, dy in [("20", "Oaxaca", 40, -260), ("03", "Baja California Sur", -330, -60)]:
    p = states.loc[states.state_id == code].geometry.iloc[0].representative_point()
    ax.annotate(text, (p.x, p.y), (p.x + dx * 1000, p.y + dy * 1000), size=10, weight="bold", ha="center",
                va="center", arrowprops=dict(arrowstyle="-", color="#262626", lw=0.8))
save(fig, "02_municipality_size")
