"""Combine the elevation tiles into one 1 km national grid, in metres, on the atlas's equal-area projection."""
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import reproject

from style import CLEAN, ROOT

TILES = sorted((ROOT / "data/raw/copernicus_dem_90m").glob("*.tif"))
N = 300  # keep a quarter of each tile's 1,200 rows and columns, about 370 m
CELL = 1000


def read_tile(path):
    with rasterio.open(path) as src:
        full = src.read(1)
        assert full.shape == (1200, 1200), path
        row, col = np.unravel_index(full.argmax(), full.shape)
        small = full.reshape(N, 4, N, 4).mean(axis=(1, 3))
        return src.bounds, small, (float(full.max()), *src.xy(row, col))


def main():
    states = gpd.read_parquet(CLEAN / "states.parquet")
    with ThreadPoolExecutor(6) as pool:
        tiles = list(pool.map(read_tile, TILES))
    west, north = min(t[0].left for t in tiles), max(t[0].top for t in tiles)
    east, south = max(t[0].right for t in tiles), min(t[0].bottom for t in tiles)
    mosaic = np.full((round((north - south) * N), round((east - west) * N)), np.nan, "float32")
    for bounds, small, _ in tiles:
        r, c = round((north - bounds.top) * N), round((bounds.left - west) * N)
        mosaic[r:r + N, c:c + N] = small

    x0, y0, x1, y1 = states.total_bounds
    x0, y1 = np.floor(x0 / CELL) * CELL, np.ceil(y1 / CELL) * CELL
    shape = (int(np.ceil((y1 - y0) / CELL)), int(np.ceil((x1 - x0) / CELL)))
    grid, transform = np.full(shape, np.nan, "float32"), from_origin(x0, y1, CELL, CELL)
    reproject(mosaic, grid, src_transform=from_origin(west, north, 1 / N, 1 / N), src_crs="EPSG:4326",
              dst_transform=transform, dst_crs=states.crs, src_nodata=np.nan, dst_nodata=np.nan,
              resampling=Resampling.average)
    grid[geometry_mask(states.geometry, shape, transform)] = np.nan
    with rasterio.open(CLEAN / "elevation_1km.tif", "w", driver="GTiff", height=shape[0], width=shape[1], count=1,
                       dtype="float32", crs=states.crs, transform=transform, nodata=np.nan, compress="deflate") as dst:
        dst.write(grid, 1)

    land = grid[np.isfinite(grid)]
    print(f"{len(TILES)} tiles, {land.size:,} km2 of land (boundary files say {states.area.sum() / 1e6:,.0f})")
    print(f"average {land.mean():,.0f} m, median {np.median(land):,.0f} m, lowest cell {land.min():,.0f} m")
    for level in (500, 1000, 1500, 2000, 3000):
        print(f"above {level:,} m: {(land > level).mean():.1%}")
    print("highest points in the 90 m tiles:", *sorted((t[2] for t in tiles), reverse=True)[:5], sep="\n  ")


if __name__ == "__main__":
    main()
