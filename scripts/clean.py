"""Turn the raw INEGI files into map-ready layers in data/clean/, joined to the 2020 census."""
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).parents[1]
RAW, CLEAN = ROOT / "data/raw", ROOT / "data/clean"
# Equal-area projection for Mexico, with INEGI's standard parallels. Units are metres.
EQUAL_AREA = "+proj=aea +lat_1=17.5 +lat_2=29.5 +lat_0=12 +lon_0=-102 +ellps=GRS80 +units=m"


def read_layer(layer):
    path = f"zip://{RAW}/MG_2020_Integrado.zip!conjunto_de_datos/{layer}.shp"
    gdf = gpd.read_file(path).to_crs(EQUAL_AREA)
    bad = ~gdf.is_valid
    if bad.any():
        before = gdf.area.sum()
        gdf.loc[bad, "geometry"] = gdf.loc[bad, "geometry"].make_valid()
        print(f"{layer}: repaired {bad.sum()} shapes, area changed {gdf.area.sum() - before:,.0f} m2")
    return gdf


def read_census():
    member = "iter_00_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_00CSV20.csv"
    cols = ["ENTIDAD", "MUN", "LOC", "NOM_ENT", "NOM_MUN", "NOM_LOC", "POBTOT"]
    with zipfile.ZipFile(RAW / "iter_00_cpv2020_csv.zip") as z, z.open(member) as f:
        df = pd.read_csv(f, usecols=cols, dtype=str, encoding="utf-8-sig")
    df["population"] = df.pop("POBTOT").astype(int)
    return df


def load(name):
    return read_census() if name == "census" else read_layer(name)


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    names = ["census", "00ent", "00mun", "00l", "00lpr"]
    with ProcessPoolExecutor(4) as pool:
        census, states, munis, polygons, points = pool.map(load, names)

    # Split totals from places before counting anything.
    is_muni = census.MUN.ne("000") & census.LOC.eq("0000")
    is_place = census.MUN.ne("000") & ~census.LOC.isin(["0000", "9998", "9999"])
    state_rows = census[census.ENTIDAD.ne("00") & census.MUN.eq("000") & census.LOC.eq("0000")]
    national = census.loc[census.ENTIDAD.eq("00") & census.LOC.eq("0000"), "population"].item()

    states = states.rename(columns={"CVEGEO": "state_id", "NOMGEO": "name"})[["state_id", "name", "geometry"]]
    states = states.merge(state_rows[["ENTIDAD", "population"]], left_on="state_id", right_on="ENTIDAD",
                          validate="1:1").drop(columns="ENTIDAD")

    muni_rows = census[is_muni].assign(muni_id=lambda d: d.ENTIDAD + d.MUN)[["muni_id", "population"]]
    munis = munis.rename(columns={"CVEGEO": "muni_id", "CVE_ENT": "state_id", "NOMGEO": "name"})
    munis = munis[["muni_id", "state_id", "name", "geometry"]].merge(muni_rows, on="muni_id", validate="1:1")
    munis["area_km2"] = munis.area / 1e6

    # One point per locality: INEGI's own point if there is one, otherwise a point inside its polygon.
    for gdf in (points, polygons):
        gdf["loc_id"] = gdf.CVE_ENT + gdf.CVE_MUN + gdf.CVE_LOC
    extra = polygons[~polygons.loc_id.isin(points.loc_id)].copy()
    extra["geometry"] = extra.representative_point()
    points["point_source"], extra["point_source"] = "published point", "inside polygon"
    keep = ["loc_id", "point_source", "geometry"]
    all_points = pd.concat([points[keep], extra[keep]], ignore_index=True)
    place_rows = census[is_place].assign(loc_id=lambda d: d.ENTIDAD + d.MUN + d.LOC)
    place_rows = place_rows.rename(columns={"ENTIDAD": "state_id", "NOM_ENT": "state", "NOM_MUN": "muni",
                                            "NOM_LOC": "name"})
    places = all_points.merge(place_rows[["loc_id", "state_id", "state", "muni", "name", "population"]],
                              on="loc_id", validate="1:1")

    checks = {
        "states": (len(states), 32),
        "municipalities": (len(munis), 2469),
        "localities": (len(places), 189432),
        "localities listed in census": (int(is_place.sum()), 189432),
        "municipal population": (int(munis.population.sum()), national),
        "state population": (int(states.population.sum()), national),
        "national population": (national, 126014024),
    }
    for label, (got, want) in checks.items():
        print(f"{'ok  ' if got == want else 'FAIL'} {label}: {got:,}")
    if any(got != want for got, want in checks.values()):
        raise SystemExit("Checks failed. Nothing saved.")

    states.to_parquet(CLEAN / "states.parquet")
    munis.to_parquet(CLEAN / "municipalities.parquet")
    places.to_parquet(CLEAN / "localities.parquet")


if __name__ == "__main__":
    main()
