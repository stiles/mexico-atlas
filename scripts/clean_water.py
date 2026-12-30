"""Cut rivers, basins and lakes to Mexico, and work out where each basin drains."""
from concurrent.futures import ProcessPoolExecutor

import geopandas as gpd
import numpy as np

from style import CLEAN, ROOT

WATER = ROOT / "data/raw/water"
BORDER = 5_000  # metres kept beyond the border, so border rivers survive


def mexico():
    states = gpd.read_parquet(CLEAN / "states.parquet")
    return gpd.GeoSeries([states.geometry.make_valid().union_all().simplify(200).buffer(0)], crs=states.crs)


def read(path, columns, area):
    """Read everything and filter here: the spatial index inside the basin file is unreadable."""
    gdf = gpd.read_file(f"zip://{WATER}/{path}", columns=columns)
    x0, y0, x1, y1 = area.to_crs(4326).total_bounds
    return gdf.cx[x0:x1, y0:y1].to_crs(area.crs)


def destination(lon, lat, endo):
    """Sea reached by a basin, from the position of its outlet. ENDO marks basins with no outlet to the sea."""
    if endo > 0:
        return "Inland"
    if lon > -99 and lat > 17.3:
        # Yucatán's north coast faces the Gulf. The Caribbean starts around its northeast corner.
        caribbean = lon > -88.9 and (lat < 20.9 or (lon > -87.3 and lat < 21.5))
        return "Caribbean" if caribbean else "Gulf of Mexico"
    return "Pacific"


def basins():
    land = mexico()
    path = "hybas_na_lev01-12_v1c.zip!hybas_na_lev08_v1c.shp"
    full = gpd.read_file(f"zip://{WATER}/{path}", columns=["HYBAS_ID", "MAIN_BAS", "NEXT_SINK", "ENDO"])  # NEXT_SINK: the sea outlet or closed low spot it drains to
    outlets = full.set_index("HYBAS_ID").geometry
    x0, y0, x1, y1 = land.to_crs(4326).total_bounds
    b = full.cx[x0:x1, y0:y1].copy()
    out = outlets.loc[b.MAIN_BAS].representative_point()
    b["drains_to"] = [destination(x, y, e) for x, y, e in zip(out.x, out.y, b.ENDO)]
    b = b.to_crs(land.crs)
    b["geometry"] = b.make_valid()
    b = gpd.clip(b, land).explode()
    b = b[b.geom_type == "Polygon"].dissolve("HYBAS_ID", as_index=False)
    b["area_km2"] = b.area / 1e6
    b.to_parquet(CLEAN / "basins.parquet")
    share = b.groupby("drains_to").area_km2.sum() / b.area_km2.sum()
    return f"basins: {len(b)}, {b.area_km2.sum():,.0f} km2 covered\n{share.round(3).to_string()}"


def rivers():
    land = mexico()
    columns = ["HYRIV_ID", "NEXT_DOWN", "MAIN_RIV", "LENGTH_KM", "DIS_AV_CMS", "UPLAND_SKM"]
    r = read("HydroRIVERS_v10_na_shp.zip!HydroRIVERS_v10_na_shp/HydroRIVERS_v10_na.shp", columns, land)
    r = r[r.intersects(land.buffer(BORDER).iloc[0])].rename(columns={"DIS_AV_CMS": "flow_m3s"})
    r.to_parquet(CLEAN / "rivers.parquet")
    lines = [f"rivers: {len(r):,} segments, {(r.flow_m3s > 10).sum():,} above 10 m3/s, {(r.flow_m3s > 100).sum():,} above 100"]
    # Do settlements in the northern states sit near rivers more than the land does?
    places = gpd.read_parquet(CLEAN / "localities.parquet")
    states = gpd.read_parquet(CLEAN / "states.parquet")
    north = ["02", "03", "05", "08", "10", "19", "25", "26", "28"]
    area = states[states.state_id.isin(north)].geometry.union_all()
    places = places[places.state_id.isin(north)]
    for flow in (1, 5):
        near = r[r.flow_m3s > flow].geometry.simplify(100).buffer(3000).union_all()
        hit = places.within(near)
        lines.append(f"north, within 3 km of a river above {flow} m3/s: {hit.mean():.0%} of settlements, "
                     f"{places.population[hit].sum() / places.population.sum():.0%} of people, "
                     f"{near.intersection(area).area / area.area:.0%} of land")
    return "\n".join(lines)


def lakes():
    land = mexico()
    lk = read("ne_10m_lakes.zip", ["name", "name_es", "featurecla"], land)
    lk = lk[lk.intersects(land.iloc[0])].copy()
    lk["area_km2"] = lk.area / 1e6
    lk.to_parquet(CLEAN / "lakes.parquet")
    return "lakes:\n" + lk.sort_values("area_km2", ascending=False)[["name", "name_es", "featurecla", "area_km2"]].to_string(index=False)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(f) for f in (basins, rivers, lakes)]:
            print(job.result(), "\n", flush=True)
