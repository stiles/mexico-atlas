"""Turn the INEGI peak tables and Smithsonian lists into data/clean/peaks.parquet and volcanoes.parquet."""
import html
import json
import re
from difflib import SequenceMatcher

import geopandas as gpd
import pandas as pd

from download_peaks import OUT, STATES
from style import CLEAN

CRS = gpd.read_parquet(CLEAN / "states.parquet").crs


def to_points(df):
    points = gpd.points_from_xy(df.lon, df.lat, crs=4326)
    return gpd.GeoDataFrame(df, geometry=points).to_crs(CRS)


def read_table(state):
    text = (OUT / f"inegi_peaks_{state}.html").read_text(encoding="utf8")
    rows = []
    for row in re.findall(r"<tr.*?</tr>", text, flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td.*?</td>", row, flags=re.S)]
        cells = [c for c in cells if c]
        if len(cells) >= 4 and re.fullmatch(r"\d\d\.\d+", cells[1]):
            name = re.sub(r"\s+[a-z]/$", "", cells[0])  # drop footnote marks
            rows.append((state, name, float(cells[1]), -abs(float(cells[2])), int(re.sub(r"\D", "", cells[3]))))
    return rows


peaks = pd.DataFrame([r for s in STATES for r in read_table(s)], columns=["state", "name", "lat", "lon", "elevation_m"])
print(f"{len(peaks)} rows from {peaks.state.nunique()} states")
peaks = to_points(peaks).sort_values("elevation_m", ascending=False, ignore_index=True)
# A peak on a state line is listed by each state. Merge rows from different states that are within 2 km and
# have nearly the same name. Keep the higher figure.
kept, states = [], {}
for i, p in peaks.iterrows():
    match = next((k for k in kept if p.state not in states[k] and peaks.geometry[k].distance(p.geometry) < 2000
                  and SequenceMatcher(None, peaks["name"][k], p["name"]).ratio() > 0.8), None)
    if match is None:
        kept.append(i)
        states[i] = [p.state]
    else:
        states[match].append(p.state)
        print(f"  same peak: {p['name']} ({p.state}, {p.elevation_m}) = {peaks["name"][match]} ({peaks.state[match]}, {peaks.elevation_m[match]})")
peaks = peaks.loc[kept].assign(state=[", ".join(states[i]) for i in kept]).reset_index(drop=True)
peaks.to_parquet(CLEAN / "peaks.parquet")
print(f"{len(peaks)} separate peaks")

volcanoes, eruptions = (pd.DataFrame([f["properties"] for f in json.loads((OUT / f"smithsonian_{n}.json").read_text())["features"]])
                        for n in ("volcanoes", "eruptions"))
v = volcanoes[volcanoes.Country.str.contains("Mexico")]
v = v[v.Elevation > 0]  # drops two underwater vents far out in the Pacific
confirmed = eruptions[eruptions.Activity_Type == "Confirmed Eruption"]
v = v.assign(eruptions_since_1500=v.Volcano_Number.map(confirmed[confirmed.StartDateYear >= 1500].groupby("Volcano_Number").size()).fillna(0).astype(int))
v = v.rename(columns={"Volcano_Number": "volcano_id", "Volcano_Name": "name", "Primary_Volcano_Type": "type", "Country": "country",
                      "Last_Eruption_Year": "last_eruption", "Elevation": "elevation_m", "Latitude": "lat", "Longitude": "lon", "Evidence_Category": "evidence"})
v = to_points(v[["volcano_id", "name", "type", "country", "last_eruption", "eruptions_since_1500", "elevation_m", "evidence", "lat", "lon"]])
v.sort_values("last_eruption", ascending=False).reset_index(drop=True).to_parquet(CLEAN / "volcanoes.parquet")
print(f"{len(v)} volcanoes above water; {(v.last_eruption >= 1500).sum()} have erupted since 1500, {(v.last_eruption >= 1900).sum()} since 1900")
