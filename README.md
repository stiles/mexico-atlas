# Mexico atlas

Mexico atlas is a collection of national maps of Mexico, along with the Python scripts that download the data, clean it and draw each map. The project is a way to learn the country's geography.

![Grayscale relief map of Mexico, with the Sierra Madre ranges, the Central Plateau and the Volcanic Belt labeled](maps/07d_relief_gray.png)

It has thirteen maps, plus four alternate versions of the relief map. They cover states, municipalities, settlements, population, metro areas, elevation, landforms, volcanoes, rivers and river basins. The data comes from Mexico's 2020 census and other public sources.

## How the pieces fit together

Mexico is divided into **states**, and states are divided into **municipalities**. Those two levels cover all the land, like states and counties in the US.

**Localities** are different. A locality is a settlement: any named place where people live. It can be one house on a ranch, a village or a big city. There is usually empty land between them.

| Level | Closest US idea | How many | Example |
| --- | --- | --- | --- |
| State, *entidad federativa* | State | 32, including Mexico City | Jalisco |
| Municipality, *municipio* | County | 2,469 | Guadalajara |
| Locality, *localidad* | Town or place, but it can be tiny | 189,432 | The city of Guadalajara, or a ranch with four people |

Everyone counted in the census belongs to one state, one municipality and one locality. Each level adds up to the same total: 126,014,024 people.

![Map of Mexico's 2,469 municipalities, which are small and tightly packed in Oaxaca and large in the north](maps/02_municipality_size.png)

## Most places are tiny, but most people live in cities

Map 3 has one dot per locality, whatever its size. Most of those dots are very small places.

| People in the locality | Localities | Share of localities | People | Share of population |
| --- | ---: | ---: | ---: | ---: |
| Fewer than 100 | 134,890 | 71.2% | 2,243,604 | 1.8% |
| 100 to 2,499 | 50,353 | 26.6% | 24,739,924 | 19.6% |
| 2,500 to 14,999 | 3,448 | 1.8% | 18,713,294 | 14.9% |
| 15,000 to 99,999 | 596 | 0.3% | 19,290,397 | 15.3% |
| 100,000 to 999,999 | 134 | 0.07% | 45,081,318 | 35.8% |
| 1 million or more | 11 | 0.01% | 15,945,487 | 12.7% |

About 7 in 10 dots are places with fewer than 100 people. Half of those have six people or fewer. All of them together hold only 1.8% of the population.

At the other end, 145 localities hold almost half the population.

Map 3 shows **where settlements are**. Map 4 shows where most people are, by sizing each place by its population.

The census often splits big cities into several localities. Mexico City's largest pieces, such as Iztapalapa, are counted separately. Map 6 shows whole cities, using the official metro areas. Each one is a group of whole municipalities. Mexico City's has 63 of them, in three states, with 21.4 million people.

![Map of Mexico's 92 metro areas. Eight cross state lines, including Mexico City, Puebla-Tlaxcala, La Laguna and Tampico](maps/06_metro_areas.png)

![Map of population density by municipality. The densest places cluster around Mexico City and other large cities](maps/05_population_density.png)

## Maps

| File | Question |
| --- | --- |
| [01_states.png](maps/01_states.png) | What are the 32 states, and where are their capitals? |
| [02_municipality_size.png](maps/02_municipality_size.png) | How finely is each state divided into municipalities? |
| [03_localities.png](maps/03_localities.png) | Where are the settlements? Every place gets the same dot. |
| [04_population.png](maps/04_population.png) | Where do people live? Bigger places get bigger circles. |
| [05_population_density.png](maps/05_population_density.png) | How crowded is each municipality? |
| [06_metro_areas.png](maps/06_metro_areas.png) | Where are the largest cities, and which metro areas cross state lines? |
| [07_relief.png](maps/07_relief.png) | What does the country look like in relief, without state borders? |
| [07a](maps/07a_relief_soft.png), [07b](maps/07b_relief_night.png), [07c](maps/07c_relief_desert.png), [07d](maps/07d_relief_gray.png) | Map 7 again in a quieter web-map style: soft, night, desert and grayscale |
| [08_ranges_plateau_belt.png](maps/08_ranges_plateau_belt.png) | Where are the main ranges, the central plateau and the volcanic belt? |
| [09_peaks_volcanoes.png](maps/09_peaks_volcanoes.png) | Where are the highest peaks and the active volcanoes? |
| [10_where_water_goes.png](maps/10_where_water_goes.png) | Where does the water go: Pacific, Gulf, Caribbean or nowhere? |
| [11_rivers_lakes.png](maps/11_rivers_lakes.png) | What are the main rivers, lakes and reservoirs? |
| [13_people_by_elevation.png](maps/13_people_by_elevation.png) | How high do people live? |
| [15_shared_basins.png](maps/15_shared_basins.png) | Which big cities share a river basin? |

Numbers 12, 14 and 16 are reserved for planned maps.

The light gray relief, 07d, is the background for maps 6, 8 and 15. `scripts/relief.py` draws it.

## Data

The data files are too big for this repository. The scripts download and rebuild them, as described in [Rebuild everything](#rebuild-everything).

### Map-ready files, in `data/clean/`

The first three files have shapes or points for mapping, plus the 2020 population.

| File | One row is | Useful columns |
| --- | --- | --- |
| `states.parquet` | A state | `state_id`, `name`, `population` |
| `municipalities.parquet` | A municipality | `muni_id`, `state_id`, `name`, `population`, `area_km2` |
| `localities.parquet` | A locality, as a point | `loc_id`, `state_id`, `state`, `muni`, `name`, `population` |

`locality_elevation.parquet` adds the elevation of each locality in meters. Join it to `localities.parquet` on `loc_id`.

| Metro file | One row is | Useful columns |
| --- | --- | --- |
| `metros.parquet` | One of 92 official metro areas | `name`, `population`, `state_ids`, `states` (how many it spans) |
| `metro_members.parquet` | A municipality that belongs to a metro area | `muni_id`, `metro_id` |

| Water file | One row is | Useful columns |
| --- | --- | --- |
| `rivers.parquet` | A stretch of river | `flow_m3s` (modeled average flow), `NEXT_DOWN` (the next stretch downstream) |
| `basins.parquet` | A small river basin | `drains_to`, `area_km2`, `NEXT_SINK` (small basins that share a code drain to the same place) |
| `lakes.parquet` | A larger lake or reservoir | `name`, `area_km2` |

| Mountain file | One row is | Useful columns |
| --- | --- | --- |
| `peaks.parquet` | One of 568 main peaks, as a point | `name`, `state`, `elevation_m` |
| `landforms.parquet` | One of 88 landform units, plus one row for reservoirs | `unit`, `province` (the larger region it belongs to), `area_km2` |
| `volcanoes.parquet` | A volcano or volcanic field that may have erupted in roughly the past 12,000 years | `name`, `last_eruption`, `eruptions_since_1500` |

`elevation_1km.tif` is different: it is a grid. Each cell is one square kilometer and holds the average elevation in meters.

The codes nest. Locality `010100263` is in municipality `01010`, which is in state `01`. Always treat codes as text, so the leading zeros survive.

### Original downloads, in `data/raw/`

| File | What it holds |
| --- | --- |
| `MG_2020_Integrado.zip` | Boundaries for states, municipalities, localities and AGEBs (areas similar to census tracts) |
| `iter_00_cpv2020_csv.zip` | 2020 census results for every level down to localities, with 286 columns |
| `copernicus_dem_90m/` | Elevation about every 90 meters, in 262 tiles (1 GB) |
| `neighbors/` | Country outlines from Natural Earth, for the land around Mexico |
| `metros/` | Metro areas and their municipalities, from SEDATU, CONAPO and INEGI |
| `peaks/` | Main peaks by state from INEGI, and volcanoes and eruptions from the Smithsonian |
| `landforms/` | Landform regions from CONABIO |
| `water/` | Rivers and basins from HydroSHEDS, lakes from Natural Earth, and named rivers from CONABIO (not used in any map) |

The maps use only total population from the census file, which also covers age, schooling, work, housing, language and religion. The AGEB boundaries are not cleaned or mapped.

### Not included

- Small lakes, coasts, beaches and islands
- Postal codes, neighborhoods and city blocks

## Rebuild everything

The code is in `scripts/`. These commands download the data, clean it and draw every map. They require [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/download.py
uv run python scripts/clean.py
uv run python scripts/map_01_states.py
uv run python scripts/map_02_municipalities.py
uv run python scripts/map_03_localities.py
uv run python scripts/map_04_population.py
uv run python scripts/map_05_density.py
uv run python scripts/download_elevation.py
uv run python scripts/clean_elevation.py
uv run python scripts/download_neighbors.py
uv run python scripts/map_07_relief.py
uv run python scripts/map_07_variants.py
uv run python scripts/clean_locality_elevation.py
uv run python scripts/map_13_people_by_elevation.py
uv run python scripts/download_water.py
uv run python scripts/clean_water.py
uv run python scripts/map_10_drainage.py
uv run python scripts/map_11_rivers.py
uv run python scripts/download_peaks.py
uv run python scripts/clean_peaks.py
uv run python scripts/map_09_peaks_volcanoes.py
uv run python scripts/download_metros.py
uv run python scripts/clean_metros.py
uv run python scripts/map_06_metros.py
uv run python scripts/map_15_shared_basins.py
uv run python scripts/download_landforms.py
uv run python scripts/clean_landforms.py
uv run python scripts/map_08_landforms.py
```

## Sources and terms

- **Boundaries, census and peaks:** [INEGI](https://www.inegi.org.mx/), Mexico's statistics and geography agency
- **Metro areas:** [Metrópolis de México 2020](https://www.datos.gob.mx/dataset/metropolis_mexico_2020), by SEDATU, CONAPO and INEGI, shared under CC BY 4.0
- **Elevation:** [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/). © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- **Volcanoes:** Smithsonian Institution, [Global Volcanism Program](https://volcano.si.edu/)
- **Rivers and basins:** [HydroSHEDS](https://www.hydrosheds.org/)
- **Lakes and neighboring countries:** [Natural Earth](https://www.naturalearthdata.com/)
- **Landform regions:** Cervantes-Zamora and others (1990), "Provincias Fisiográficas de México", *Atlas Nacional de México*, UNAM, via [CONABIO](http://www.conabio.gob.mx/informacion/gis/maps/geo/rfisio4mgw.zip). Its metadata bars for-profit use, so map 8 should not be used commercially.

This is a non-commercial project. The [MIT license](LICENSE) covers the code. The data, and maps made from it, remain subject to each source's terms.
