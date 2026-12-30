"""Download the official 2020 metro areas (under 1 MB) from the data service at datos.gob.mx."""
import json
import urllib.request

from download import RAW

API = "https://www.datos.gob.mx/api/3/action/datastore_search?limit=5000&resource_id="
FOLDER = RAW / "metros"
# file name: (table id at datos.gob.mx, expected rows)
TABLES = {
    "metro_municipalities": ("4d6f570f-f2fc-45e5-af32-08f42a46265b", 421),
    "metro_summary": ("622497d1-7a92-43e1-8279-e8c286889509", 92),
}

if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, (table, rows) in TABLES.items():
        path = FOLDER / f"{name}.json"
        if path.exists():
            print(f"have  {path.name}")
            continue
        request = urllib.request.Request(API + table, headers={"User-Agent": "mexico-atlas"})
        records = json.load(urllib.request.urlopen(request, timeout=90))["result"]["records"]
        if len(records) != rows:
            raise SystemExit(f"{name} has {len(records)} rows, expected {rows}. Nothing saved.")
        path.write_text(json.dumps(records, ensure_ascii=False))
        print(f"saved {path.name}")
