"""Download rivers, basins and lakes (about 390 MB). Saved files are skipped."""
import zipfile
from concurrent.futures import ThreadPoolExecutor

from download import CHUNK, RAW, get_range

FILES = {
    "HydroRIVERS_v10_na_shp.zip": "https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_na_shp.zip",
    "hybas_na_lev01-12_v1c.zip": "https://data.hydrosheds.org/file/hydrobasins/standard/hybas_na_lev01-12_v1c.zip",
    "ne_10m_lakes.zip": "https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes.zip",
    "hidro4mgw.zip": "http://www.conabio.gob.mx/informacion/gis/maps/geo/hidro4mgw.zip",
}

if __name__ == "__main__":
    OUT = RAW / "water"
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(10) as pool:
        for name, url in sorted(FILES.items(), key=lambda f: "hybas" in f[0]):  # biggest last
            path = OUT / name
            if path.exists():
                print(f"have  {name}")
                continue
            size, step = get_range(url, 0, 3)[1], CHUNK // 2
            part = path.with_suffix(".part")
            with open(part, "wb") as f:
                for data in pool.map(lambda o: get_range(url, o, min(o + step, size) - 1)[0], range(0, size, step)):
                    f.write(data)
            bad = zipfile.ZipFile(part).testzip()  # every file inside carries its own checksum
            if part.stat().st_size != size or bad:
                raise SystemExit(f"{name} is damaged ({bad}). Left as {part}.")
            part.rename(path)
            print(f"saved {name} ({size / 1e6:.0f} MB)", flush=True)
