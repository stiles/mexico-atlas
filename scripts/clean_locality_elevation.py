"""Give every locality an elevation from the 90 m tiles, and compare it with the altitude in the census."""
import zipfile
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from style import CLEAN, ROOT

TILES = ROOT / "data/raw/copernicus_dem_90m"


def sample(group):
    (lat, lon), rows = group
    path = TILES / f"Copernicus_DSM_COG_30_N{lat:02d}_00_W{-lon:03d}_00_DEM.tif"
    if not path.exists():
        return pd.Series(np.nan, index=rows.index)
    with rasterio.open(path) as src:
        r, c = rasterio.transform.rowcol(src.transform, rows.x.values, rows.y.values)
        values = src.read(1)[np.clip(r, 0, src.height - 1), np.clip(c, 0, src.width - 1)]
    return pd.Series(values, index=rows.index)


def main():
    places = gpd.read_parquet(CLEAN / "localities.parquet")
    points = places.to_crs(4326).geometry
    xy = pd.DataFrame({"x": points.x, "y": points.y})
    keys = [np.floor(xy.y).astype(int), np.floor(xy.x).astype(int)]
    with ThreadPoolExecutor(6) as pool:
        places["elevation_m"] = pd.concat(pool.map(sample, list(xy.groupby(keys))))

    member = "iter_00_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_00CSV20.csv"
    with zipfile.ZipFile(ROOT / "data/raw/iter_00_cpv2020_csv.zip") as z, z.open(member) as f:
        census = pd.read_csv(f, usecols=["ENTIDAD", "MUN", "LOC", "ALTITUD"], dtype=str, encoding="utf-8-sig")
    census["loc_id"] = census.ENTIDAD + census.MUN + census.LOC
    census["census_altitude_m"] = pd.to_numeric(census.ALTITUD, errors="coerce")
    out = places[["loc_id", "population", "elevation_m"]].merge(
        census[["loc_id", "census_altitude_m"]], on="loc_id", how="left", validate="1:1")

    gap = (out.elevation_m - out.census_altitude_m).abs()
    print(f"{len(out):,} localities, {out.elevation_m.isna().sum()} without elevation, "
          f"{out.census_altitude_m.isna().sum()} without a census altitude")
    print(f"gap between sources: median {gap.median():.0f} m, 95% within {gap.quantile(.95):.0f} m, "
          f"{(gap > 200).sum():,} over 200 m, holding {out.population[gap > 200].sum():,} people")
    for level in (1000, 1500, 2000, 2500):
        share = [out.population[out[c] > level].sum() / out.population.sum() for c in ("elevation_m", "census_altitude_m")]
        print(f"people above {level:,} m: {share[0]:.1%} from tiles, {share[1]:.1%} from census altitudes")
    out.drop(columns="population").to_parquet(CLEAN / "locality_elevation.parquet")


if __name__ == "__main__":
    main()
