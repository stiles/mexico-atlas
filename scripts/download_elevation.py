"""Download Copernicus 90 m elevation tiles that touch Mexico (about 1 GB). Saved tiles are skipped."""
import math
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box

ROOT = Path(__file__).parents[1]
OUT = ROOT / "data/raw/copernicus_dem_90m"
URL = "https://copernicus-dem-90m.s3.amazonaws.com/{0}/{0}.tif"
NO_TILE = {"Copernicus_DSM_COG_30_N21_00_W093_00_DEM"}  # not published: almost all open sea


def tile_names():
    mexico = gpd.read_parquet(ROOT / "data/clean/states.parquet").to_crs(4326).geometry.make_valid().union_all()
    x0, y0, x1, y1 = mexico.bounds
    for lat in range(math.floor(y0), math.ceil(y1)):
        for lon in range(math.floor(x0), math.ceil(x1)):
            if mexico.intersects(box(lon, lat, lon + 1, lat + 1)):
                yield f"Copernicus_DSM_COG_30_N{lat:02d}_00_W{-lon:03d}_00_DEM"


def fetch(name):
    path = OUT / f"{name}.tif"
    if path.exists():
        return "have"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(URL.format(name), timeout=60) as response:
                size = int(response.headers["Content-Length"])
                data = response.read()
            if len(data) != size:
                raise OSError("Incomplete download")
            part = path.with_suffix(".part")
            part.write_bytes(data)
            part.rename(path)
            return "saved"
        except (OSError, urllib.error.URLError) as error:
            problem = error
    return f"FAILED {name}: {problem}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = [n for n in tile_names() if n not in NO_TILE]
    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(fetch, names))
    failed = [r for r in results if r.startswith("FAILED")]
    print(f"{len(names)} tiles: {results.count('saved')} saved, {results.count('have')} already here")
    if failed:
        raise SystemExit("\n".join(failed))
