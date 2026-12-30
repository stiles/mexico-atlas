"""Download INEGI's main-peaks table for each state and the Smithsonian volcano lists (about 15 MB)."""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from download import RAW

STATES = ("Ags BC BCS Camp Coah Col Chis Chih CDMX Dgo Gto Gro Hgo Jal Mex Mich Mor Nay NL Oax Pue Qro QRoo SLP Sin Son "
          "Tab Tamps Tlax Ver Yuc Zac").split()
SMITHSONIAN = ("https://webservices.volcano.si.edu/geoserver/GVP-VOTW/ows?service=WFS&version=2.0.0&request=GetFeature"
               "&outputFormat=application/json&typeName=GVP-VOTW:Smithsonian_VOTW_Holocene_")
FILES = {f"inegi_peaks_{s}.html": f"https://www.inegi.org.mx/app/cuadroentidad/{s}/2024/01/1_3" for s in STATES}
FILES |= {f"smithsonian_{n.lower()}.json": SMITHSONIAN + n for n in ("Volcanoes", "Eruptions")}
OUT = RAW / "peaks"


def fetch(item):
    name, url = item
    path = OUT / name
    if path.exists():
        return f"have  {name}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(request, timeout=90).read()
    # A wrong address can still return a page, so look for the content we need.
    good = json.loads(data)["features"] if name.endswith("json") else b"Altitud" in data
    if not good:
        return f"BAD   {name}"
    path.write_bytes(data)
    return f"saved {name}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(fetch, FILES.items()))
    print("\n".join(results))
    if any(r.startswith("BAD") for r in results):
        raise SystemExit("Some files did not contain the expected data.")
