"""Download Natural Earth country outlines (about 5 MB), used to draw the land around Mexico."""
import urllib.request
import zipfile

from download import RAW

URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"
PATH = RAW / "neighbors" / "ne_10m_admin_0_countries.zip"

if __name__ == "__main__":
    if PATH.exists():
        raise SystemExit(f"have  {PATH.name}")
    PATH.parent.mkdir(parents=True, exist_ok=True)
    part = PATH.with_suffix(".part")
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    part.write_bytes(urllib.request.urlopen(request, timeout=90).read())
    if zipfile.ZipFile(part).testzip():
        raise SystemExit(f"{PATH.name} is damaged. Left as {part}.")
    part.rename(PATH)
    print(f"saved {PATH.name}")
