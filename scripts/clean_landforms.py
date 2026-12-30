"""Group CONABIO's 88 landform units into Mexico's 15 physiographic provinces.

The file has the small units but not the provinces they belong to. The grouping below is ours. It follows the
units' numbering, INEGI's description of the 15 provinces, and where each unit sits on the map.
"""
import geopandas as gpd

from download_landforms import PATH
from style import CLEAN

PROVINCES = {
    "Península de Baja California": range(1, 6),
    "Llanura Sonorense": range(6, 9),
    "Sierra Madre Occidental": range(9, 18),
    "Sierras y Llanuras del Norte": range(18, 23),
    "Sierra Madre Oriental": range(23, 31),
    "Grandes Llanuras de Norteamérica": [31],
    "Llanura Costera del Pacífico": range(32, 36),
    "Llanura Costera del Golfo Norte": [36, 37, 38, 39, 88],
    "Mesa del Centro": range(40, 47),  # 40 is in Zacatecas, despite a name that suggests Tamaulipas
    "Eje Neovolcánico": range(47, 62),
    "Península de Yucatán": range(62, 65),
    "Sierra Madre del Sur": range(65, 75),
    "Llanura Costera del Golfo Sur": range(75, 78),
    "Sierras de Chiapas y Guatemala": range(78, 83),
    "Cordillera Centroamericana": [83, 84, 85, 86],  # 86 is by Tacaná volcano, though its name says Golfo Norte
}
OTHER = {87: "Islas Revillagigedo", 99: "Cuerpo de agua"}  # Pacific islands and two reservoirs

lookup = {unit: name for name, units in PROVINCES.items() for unit in units} | OTHER
crs = gpd.read_parquet(CLEAN / "states.parquet").crs
units = gpd.read_file(PATH).to_crs(crs)
assert set(units.NUM_PROV) == set(lookup), "The units in the file have changed"
units["province"] = units.NUM_PROV.map(lookup)
# Unit names are as published: capitals, no accents.
units["unit"] = units.NOM_PROVIN.str.replace(r"^PROVINCIAS? (DE )?(?=\S)", "", regex=True)
units = units.rename(columns={"NUM_PROV": "unit_id"}).dissolve("unit_id", as_index=False)[["unit_id", "unit", "province", "geometry"]]
units["area_km2"] = units.area / 1e6
units.to_parquet(CLEAN / "landforms.parquet")
print(units.groupby("province").area_km2.agg(["count", "sum"]).round(0).to_string())
