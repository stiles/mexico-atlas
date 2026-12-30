"""Download landform regions of Mexico from CONABIO (under 1 MB)."""
import urllib.request
import zipfile

from download import RAW

URL = "http://www.conabio.gob.mx/informacion/gis/maps/geo/rfisio4mgw.zip"
PATH = RAW / "landforms" / "rfisio4mgw.zip"

if __name__ == "__main__":
    if PATH.exists():
        raise SystemExit(f"have  {PATH.name}")
    PATH.parent.mkdir(parents=True, exist_ok=True)
    part = PATH.with_suffix(".part")
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    part.write_bytes(urllib.request.urlopen(request, timeout=90).read())
    if not zipfile.is_zipfile(part) or zipfile.ZipFile(part).testzip():  # a missing file comes back as a web page
        raise SystemExit(f"{PATH.name} is damaged. Left as {part}.")
    part.rename(PATH)
    print(f"saved {PATH.name}")
