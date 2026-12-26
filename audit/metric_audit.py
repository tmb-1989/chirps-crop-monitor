"""V3 metric audit (SCOPING-V3.md, phase 1): which stress metric has skill
for each staple zone, and from how early in the season?

Steps
  extract   zonal stats of the crop-specific WRSI sample -> crop_zonal.csv
  coverage  which products cover which zones            -> coverage.csv
  skill     national production-weighted index of each candidate vs
            detrended FAOSTAT yield, at five points in the season
                                                         -> skill.csv

Candidates per (country, commodity, product season):
  crop_do    crop-specific current WRSI (no-start pixels counted as 0)
  crop_eo    crop-specific projected end-of-season WRSI
  crop_er    the projection as % of median
  sos        start-of-season anomaly, dekads (negative = late)
  land_pctm  Landscape WRSI, % of median (the current feed)
  rain       season-to-date CHIRPS rainfall, % of the 2002-26 median
  soil       FLDAS root-zone soil moisture, % of mean

Inputs (all under data/raw/, gitignored): wrsi_crop/ (audit/crop_wrsi.py),
audit/monitor_mini.sqlite (read-only copy of the mini's archive),
audit/fao/ (FAOSTAT Production_Crops_Livestock, Africa bulk file).

Usage: python audit/metric_audit.py [extract|coverage|skill|all]
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import zipfile

import numpy as np
import pandas as pd
import rasterio
import rasterio.features
from rasterio.io import MemoryFile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "audit"))
from crop_wrsi import (PRODUCTS, SEASONS, FRACTIONS, sample_dekads,  # noqa: E402
                       file_year, path_for)

AUD = ROOT / "data" / "raw" / "audit"
OUT = ROOT / "audit" / "results"
DB = AUD / "monitor_mini.sqlite"
COMPOSITES = {"ken_grain_basket", "zmb_maize_belt", "zaf_maize_triangle"}
MIN_COVER = 0.5          # share of a zone's pixels a product must cover
TREND = (2002, 2024)     # FAOSTAT ends 2024
FAO_AREA = {"KEN": "Kenya", "ETH": "Ethiopia",
            "TZA": "United Republic of Tanzania", "UGA": "Uganda",
            "RWA": "Rwanda", "ZMB": "Zambia", "MWI": "Malawi",
            "ZWE": "Zimbabwe", "MOZ": "Mozambique", "MDG": "Madagascar",
            "ZAF": "South Africa", "NGA": "Nigeria", "GHA": "Ghana",
            "CIV": "Côte d'Ivoire", "BEN": "Benin"}
FAO_ITEM = {"Maize": "Maize (corn)", "Sorghum": "Sorghum",
            "Wheat": "Wheat", "Rice": "Rice", "Millet": "Millet"}


def dekad_date(year: int, dekad: int) -> dt.date:
    return dt.date(year, (dekad - 1) // 3 + 1, (1, 11, 21)[(dekad - 1) % 3])


def staple_zones() -> pd.DataFrame:
    con = sqlite3.connect(DB)
    z = pd.read_sql_query(
        "SELECT zone_key, iso3, name, crop, seasons FROM zones "
        "WHERE coalesce(sector,'staple')='staple'", con)
    con.close()
    z = z[~z.zone_key.isin(COMPOSITES)]
    w = pd.read_csv(ROOT / "data/econ/production_weights.csv")[
        ["zone_key", "commodity", "share_national"]]
    return z.merge(w, on="zone_key", how="left")


# ---------------------------------------------------------------- extract
def _stats(layer: str, v: np.ndarray) -> dict:
    n = v.size
    if not n:
        return {"n": 0}
    if layer in ("do", "eo"):
        ok = v[(v >= 1) & (v <= 100)]
        ns = int((v == 253).sum())                 # no start (late) = failed
        den = ok.size + ns
        return {"n": n, "valid": den / n,
                "mean": ok.sum() / den if den else np.nan,
                "mean_started": ok.mean() if ok.size else np.nan,
                "no_start": ns / n, "yet_to_start": float((v == 254).mean())}
    if layer == "er":
        ok = v[(v >= 1) & (v <= 252)]
        return {"n": n, "valid": ok.size / n,
                "mean": ok.mean() if ok.size else np.nan,
                "no_start": float((v == 253).mean()),
                "yet_to_start": float((v == 254).mean())}
    if layer == "dd":                              # 100 = average onset
        ok = v[(v >= 80) & (v <= 149)]
        return {"n": n, "valid": ok.size / n,
                "mean": (ok - 100).mean() if ok.size else np.nan,
                "yet_to_start": float((v == 150).mean())}
    raise ValueError(layer)


def extract() -> pd.DataFrame:
    zones = staple_zones()
    gj = json.loads((ROOT / "data/zones/zones.geojson").read_text())
    geoms = {f["properties"]["zone_key"]: f["geometry"]
             for f in gj["features"]
             if f["properties"]["zone_key"] in set(zones.zone_key)}
    rows = []
    for code in PRODUCTS:
        masks, grid = None, None
        for season in SEASONS:
            for i, dekad in enumerate(sample_dekads(code)):
                zp = path_for(code, season, dekad)
                if not zp.exists():
                    continue
                zf = zipfile.ZipFile(zp)
                stem = zp.stem[:-2]                 # w202415sa -> w202415
                for layer in ("do", "eo", "er", "dd"):
                    name = f"{stem}{layer}.tif"
                    if name not in zf.namelist():
                        continue
                    with MemoryFile(zf.read(name)) as mf, mf.open() as r:
                        a = r.read(1)
                        g = (r.shape, tuple(r.transform)[:6])
                        if g != grid:               # grid can differ by year
                            grid = g
                            masks = {}
                            for k, geom in geoms.items():
                                try:
                                    masks[k] = rasterio.features.geometry_mask(
                                        [geom], r.shape, r.transform,
                                        invert=True, all_touched=True)
                                except ValueError:
                                    masks[k] = np.zeros(r.shape, bool)
                        for k, m in masks.items():
                            s = _stats(layer, a[m].astype(float))
                            if s["n"]:
                                rows.append({"product": code, "season": season,
                                             "point": i, "dekad": dekad,
                                             "zone_key": k, "layer": layer,
                                             **s})
        print(f"extracted {code}", flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(AUD / "crop_zonal.csv", index=False)
    return df


# --------------------------------------------------------------- coverage
def coverage() -> pd.DataFrame:
    cz = pd.read_csv(AUD / "crop_zonal.csv")
    end = cz[(cz.layer == "do") & (cz.point == len(FRACTIONS) - 1)]
    cov = end.groupby(["zone_key", "product"]).valid.mean().unstack()
    cov = staple_zones().set_index("zone_key")[
        ["iso3", "crop", "commodity", "seasons"]].join(cov).round(2)
    cov.to_csv(OUT / "coverage.csv")
    return cov


# ------------------------------------------------------------------ skill
def fao_yield() -> pd.DataFrame:
    """Long frame: iso3, commodity, year, yield, official (bool)."""
    f = pd.read_csv(AUD / "fao/Production_Crops_Livestock_E_Africa.csv",
                    encoding="utf-8", low_memory=False)
    f = f[f.Element == "Yield"]
    rows = []
    for iso, area in FAO_AREA.items():
        for com, item in FAO_ITEM.items():
            r = f[(f.Area == area) & (f.Item == item)]
            if r.empty:
                continue
            r = r.iloc[0]
            for y in range(TREND[0], TREND[1] + 1):
                v = r.get(f"Y{y}")
                if pd.notna(v):
                    rows.append((iso, com, y, float(v),
                                 r.get(f"Y{y}F") == "A"))
    return pd.DataFrame(rows, columns=["iso3", "commodity", "year",
                                       "yield", "official"])


def detrend(s: pd.Series) -> pd.Series:
    """% deviation from a linear trend (index = year)."""
    s = s.dropna()
    b = np.polyfit(s.index.values, s.values, 1)
    return (s / np.polyval(b, s.index.values) - 1) * 100


def _diff_corr(x: pd.Series, y: pd.Series) -> float:
    """Correlation of year-on-year changes (metric change vs % yield
    change) over consecutive years: a check that does not depend on how
    the yield trend is removed."""
    j = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    j = j[(j.index.to_series().diff() == 1)
          | (j.index.to_series().diff(-1) == -1)]
    d = pd.concat([j.x.diff(), j.y.pct_change() * 100], axis=1)[
        j.index.to_series().diff() == 1].dropna()
    return d.x.corr(d.y) if len(d) >= 10 else np.nan


def db_candidates(zones: list[str]) -> dict:
    con = sqlite3.connect(DB)
    q = ("SELECT zone_key, dataset, granule_start, value FROM observations "
         "WHERE dataset IN ('lwrsi_africa_dekad_pctm',"
         "'chirps3local_dekad_data',"
         "'soilmoisture-0-100cm_global_month_pctm') AND zone_key IN (%s) "
         "AND granule_start >= '2001-01-01'" % ",".join("?" * len(zones)))
    o = pd.read_sql_query(q, con, params=zones)
    con.close()
    o["granule_start"] = pd.to_datetime(o.granule_start)
    return {d: g.pivot_table(index="granule_start", columns="zone_key",
                             values="value")
            for d, g in o.groupby("dataset")}


def skill() -> pd.DataFrame:
    zones = staple_zones()
    cz = pd.read_csv(AUD / "crop_zonal.csv")
    cov = coverage()
    yld = fao_yield()
    cand = db_candidates(zones.zone_key.tolist())
    lw = cand["lwrsi_africa_dekad_pctm"]
    rain = cand["chirps3local_dekad_data"]
    soil = cand["soilmoisture-0-100cm_global_month_pctm"]
    rows, series = [], []
    for code, (_label, _p, dks) in PRODUCTS.items():
        if _p is None:      # window-only: zones no crop product covers
            real = [c for c in PRODUCTS if PRODUCTS[c][1] and c in cov]
            covered = cov.index[cov[real].fillna(0).max(axis=1) < MIN_COVER]
        else:
            covered = cov.index[cov.get(code, pd.Series(dtype=float))
                                .fillna(0) >= MIN_COVER]
        zc = zones[zones.zone_key.isin(covered)].dropna(
            subset=["commodity", "share_national"])
        zc = zc[zc.commodity.isin(FAO_ITEM)]
        for (iso, com), g in zc.groupby(["iso3", "commodity"]):
            y = yld[(yld.iso3 == iso) & (yld.commodity == com)] \
                .set_index("year")["yield"]
            if len(y) < 15:
                continue
            dev = detrend(y)
            w = g.set_index("zone_key").share_national.astype(float)
            zk = list(w.index)

            def national(frame: pd.DataFrame) -> pd.Series:
                """share-weighted mean across the group's zones, by season"""
                f = frame.reindex(columns=zk)
                return (f * w).sum(axis=1, min_count=1) / \
                    f.notna().mul(w).sum(axis=1)

            for i, dekad in enumerate(sample_dekads(code)):
                c = cz[(cz["product"] == code) & (cz.point == i)
                       & cz.zone_key.isin(zk)]
                idx = {}
                for lay, nm in (("do", "crop_do"), ("eo", "crop_eo"),
                                ("er", "crop_er"), ("dd", "sos")):
                    idx[nm] = national(c[c.layer == lay].pivot_table(
                        index="season", columns="zone_key", values="mean"))
                # like-for-like database candidates at the same dekad
                d_of = {s: pd.Timestamp(dekad_date(
                    file_year(code, s, dekad), dekad)) for s in SEASONS}
                start = {s: pd.Timestamp(dekad_date(
                    file_year(code, s, dks[0]), dks[0])) for s in SEASONS}
                idx["land_pctm"] = national(pd.DataFrame(
                    {s: lw.reindex([d_of[s]]).iloc[0] if d_of[s] in lw.index
                     else pd.Series(dtype=float) for s in SEASONS}).T)
                tot = pd.DataFrame({s: rain.loc[start[s]:d_of[s]].sum(
                    min_count=3) for s in SEASONS}).T
                idx["rain"] = national(tot / tot.median() * 100)
                idx["soil"] = national(pd.DataFrame(
                    {s: soil.reindex([d_of[s].replace(day=1)]).iloc[0]
                     if d_of[s].replace(day=1) in soil.index
                     else pd.Series(dtype=float) for s in SEASONS}).T)
                for nm, s in idx.items():
                    j = pd.concat([s.rename("x"), dev.rename("y")],
                                  axis=1).dropna()
                    for yr, r in j.iterrows():
                        series.append((code, iso, com, i, nm, yr, r.x, r.y))
                    if len(j) >= 12 and j.x.std() > 0:
                        rows.append({
                            "product": code, "iso3": iso, "commodity": com,
                            "point": i, "frac": FRACTIONS[i],
                            "dekad": dekad, "metric": nm, "n": len(j),
                            "r": j.x.corr(j.y),
                            "rho": j.x.corr(j.y, method="spearman"),
                            "r_diff": _diff_corr(s, y),
                            "zones": len(zk),
                            "share": round(float(w.sum()), 2)})
    sk = pd.DataFrame(rows)
    sk.to_csv(OUT / "skill.csv", index=False)
    pd.DataFrame(series, columns=["product", "iso3", "commodity", "point",
                                  "metric", "season", "x", "yield_dev"]) \
        .to_csv(OUT / "skill_series.csv", index=False)
    return sk


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("extract", "all"):
        extract()
    if step in ("coverage", "all"):
        print(coverage().to_string())
    if step in ("skill", "all"):
        s = skill()
        print(s.pivot_table(index=["product", "iso3", "commodity", "metric"],
                            columns="frac", values="r").round(2).to_string())
