"""Build metro areas from their member municipalities, and check them against the published totals."""
import geopandas as gpd
import pandas as pd

from download_metros import FOLDER
from style import CLEAN

# dtype=False keeps codes such as 01001 as text.
members = pd.read_json(FOLDER / "metro_municipalities.json", dtype=False)[["cvegeo", "cve_met"]]
members.columns = ["muni_id", "metro_id"]
summary = pd.read_json(FOLDER / "metro_summary.json", dtype=False).set_index("clave_metropoli")
munis = gpd.read_parquet(CLEAN / "municipalities.parquet").merge(members, on="muni_id", validate="1:1")

metros = munis.dissolve("metro_id", aggfunc={"population": "sum", "area_km2": "sum", "muni_id": "size",
                                             "state_id": lambda ids: ",".join(sorted(set(ids)))})
metros = metros.rename(columns={"muni_id": "municipalities", "state_id": "state_ids"})
metros["name"], metros["kind"] = summary.nombre, summary.tipo
metros["states"] = metros.state_ids.str.count(",") + 1

published = summary.poblacion.astype(int).reindex(metros.index)
checks = {"municipalities matched": (len(munis), 421), "metro areas": (len(metros), 92),
          "populations equal to published": (int((metros.population == published).sum()), 92)}
for label, (got, want) in checks.items():
    print(f"{'ok  ' if got == want else 'FAIL'} {label}: {got}")
if any(got != want for got, want in checks.values()):
    raise SystemExit("Checks failed. Nothing saved.")
metros.reset_index().to_parquet(CLEAN / "metros.parquet")
members.to_parquet(CLEAN / "metro_members.parquet")
