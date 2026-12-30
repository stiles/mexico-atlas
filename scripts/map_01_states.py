"""Map 1. What are the 32 states, and where are their capitals?"""
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle

from style import BACKGROUND, MUTED, load, national_map, save

LAND, INK = "#E0E0DE", "#000000"

# state code: (short name, capital as the census names it, capital as labelled)
STATES = {
    "01": ("Aguascalientes", "Aguascalientes", "Aguascalientes"),
    "02": ("Baja California", "Mexicali", "Mexicali"),
    "03": ("Baja California Sur", "La Paz", "La Paz"),
    "04": ("Campeche", "San Francisco de Campeche", "Campeche"),
    "05": ("Coahuila", "Saltillo", "Saltillo"),
    "06": ("Colima", "Colima", "Colima"),
    "07": ("Chiapas", "Tuxtla Gutiérrez", "Tuxtla Gutiérrez"),
    "08": ("Chihuahua", "Chihuahua", "Chihuahua"),
    "09": ("CDMX", "Cuauhtémoc", "Ciudad de México"),
    "10": ("Durango", "Victoria de Durango", "Durango"),
    "11": ("Guanajuato", "Guanajuato", "Guanajuato"),
    "12": ("Guerrero", "Chilpancingo de los Bravo", "Chilpancingo"),
    "13": ("Hidalgo", "Pachuca de Soto", "Pachuca"),
    "14": ("Jalisco", "Guadalajara", "Guadalajara"),
    "15": ("Estado de México", "Toluca de Lerdo", "Toluca"),
    "16": ("Michoacán", "Morelia", "Morelia"),
    "17": ("Morelos", "Cuernavaca", "Cuernavaca"),
    "18": ("Nayarit", "Tepic", "Tepic"),
    "19": ("Nuevo León", "Monterrey", "Monterrey"),
    "20": ("Oaxaca", "Oaxaca de Juárez", "Oaxaca"),
    "21": ("Puebla", "Heroica Puebla de Zaragoza", "Puebla"),
    "22": ("Querétaro", "Santiago de Querétaro", "Querétaro"),
    "23": ("Quintana Roo", "Chetumal", "Chetumal"),
    "24": ("San Luis Potosí", "San Luis Potosí", "San Luis Potosí"),
    "25": ("Sinaloa", "Culiacán Rosales", "Culiacán"),
    "26": ("Sonora", "Hermosillo", "Hermosillo"),
    "27": ("Tabasco", "Villahermosa", "Villahermosa"),
    "28": ("Tamaulipas", "Ciudad Victoria", "Ciudad Victoria"),
    "29": ("Tlaxcala", "Tlaxcala de Xicohténcatl", "Tlaxcala"),
    "30": ("Veracruz", "Xalapa-Enríquez", "Xalapa"),
    "31": ("Yucatán", "Mérida", "Mérida"),
    "32": ("Zacatecas", "Zacatecas", "Zacatecas"),
}
# States labelled only in the close-up: name position in km on the map grid, then capital offset (dx, dy, align).
INSET = {
    "01": ((-20, 1116), (9, 0, "left")),
    "11": ((60, 955), (-9, 0, "right")),
    "22": ((215, 985), (9, 0, "left")),
    "13": ((345, 937), (9, 0, "left")),
    "15": ((200, 840), (-9, 0, "right")),
    "09": ((302, 803), None),
    "29": ((445, 838), (9, 0, "left")),
    "21": ((450, 742), (9, 0, "left")),
    "17": ((295, 732), (-9, 0, "right")),
}
# Nudges in km that keep the national labels apart.
NAME_NUDGE = {
    "26": (0, 40), "08": (0, 75), "19": (-55, 107), "28": (-25, -55), "25": (-55, 97), "32": (32, 80),
    "24": (72, 70), "14": (-115, -78), "06": (-27, -45), "16": (60, -30), "12": (-52, 52), "20": (-14, -82),
    "27": (-20, 76), "31": (0, -20), "04": (0, -40), "23": (20, 0),
}
CAP_NUDGE = {"10": (0, -30, "center"), "05": (-14, 0, "right"), "04": (-14, 0, "right")}

states = load("states")
places = load("localities", simplify=None)
fig, ax = national_map(
    "Mexico's 32 states and their capitals",
    "Mexico has 31 states plus Ciudad de México (CDMX), the national capital. The close-up labels nine crowded\n"
    "entities in the center.",
    "Source: INEGI, Marco Geoestadístico and census, 2020. Equal-area projection.", states)
inset = ax.inset_axes([0.657, 0.62, 0.343, 0.38])
box = (-110_000, 700_000, 540_000, 1_140_000)
inset.set(xlim=(box[0], box[2]), ylim=(box[1], box[3]), facecolor=BACKGROUND)
for s in inset.spines.values():
    s.set(color=MUTED, linewidth=0.8)
ax.add_patch(Rectangle(box[:2], box[2] - box[0], box[3] - box[1], fill=False, ec=MUTED, lw=0.8, zorder=4))
for a in (ax, inset):
    states.plot(ax=a, color=LAND, edgecolor="white", linewidth=0.9)
    a.set_aspect("equal")
inset.set(xticks=[], yticks=[], xlabel="", ylabel="")

halo = [pe.withStroke(linewidth=2.5, foreground="white")]
for _, st in states.iterrows():
    name, official, label = STATES[st.state_id]
    match = places[(places.state_id == st.state_id) & (places.name == official)]
    assert len(match), f"No locality called {official}"
    cap = match.loc[match.population.idxmax()]
    cx, cy = cap.geometry.x, cap.geometry.y
    crowded = st.state_id in INSET
    ax.scatter(cx, cy, s=4 if crowded else 12, color=INK, zorder=5)
    if box[0] < cx < box[2] and box[1] < cy < box[3]:
        inset.scatter(cx, cy, s=12, color=INK, zorder=5)
    if crowded:
        a, ((nx, ny), nudge) = inset, INSET[st.state_id]
        nx, ny = nx * 1000, ny * 1000
    else:
        a, nudge = ax, CAP_NUDGE.get(st.state_id, (14, 0, "left"))
        point = st.geometry.representative_point()
        dx, dy = NAME_NUDGE.get(st.state_id, (0, 0))
        nx, ny = point.x + dx * 1000, point.y + dy * 1000
    a.text(nx, ny, name, size=9, weight="bold", color=INK, ha="center", va="center", path_effects=halo, zorder=6)
    if nudge is None:  # Ciudad de México is its own capital, so one label is enough
        continue
    dx, dy, align = nudge
    a.text(cx + dx * 1000, cy + dy * 1000, label, size=8.5, color=INK, ha=align, va="center", path_effects=halo, zorder=6)
save(fig, "01_states")
