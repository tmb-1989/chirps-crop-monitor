"""Pooled regional skill: standardise each candidate and the yield
deviation within country, pool the countries a product covers, and
bootstrap whole seasons (countries share droughts, so years are the
independent unit). Reads audit/results/skill_series.csv.

Usage: python audit/pooled.py
"""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd

OUT = pathlib.Path(__file__).resolve().parent / "results"
# groups with no plausible water-limited signal in the national yield
# series are left out of the pool (see AUDIT-WRSI-METRIC.md)
EXCLUDE: set[tuple[str, str]] = set()
B = 2000


def pooled(df: pd.DataFrame, rng) -> tuple[float, float, float, int]:
    z = df.copy()
    grp = z.groupby(["iso3", "commodity"])
    z["zx"] = grp.x.transform(lambda s: (s - s.mean()) / s.std())
    z["zy"] = grp.yield_dev.transform(lambda s: (s - s.mean()) / s.std())
    z = z.dropna(subset=["zx", "zy"])
    if len(z) < 30:
        return np.nan, np.nan, np.nan, len(z)
    r = z.zx.corr(z.zy)
    years = z.season.unique()
    by = {y: g for y, g in z.groupby("season")}
    bs = []
    for _ in range(B):
        s = pd.concat([by[y] for y in rng.choice(years, len(years))])
        bs.append(s.zx.corr(s.zy))
    return r, np.percentile(bs, 5), np.percentile(bs, 95), len(z)


def main() -> int:
    s = pd.read_csv(OUT / "skill_series.csv")
    s = s[~s.set_index(["iso3", "commodity"]).index.isin(EXCLUDE)]
    rng = np.random.default_rng(0)
    rows = []
    for (prod, point, metric), g in s.groupby(["product", "point", "metric"]):
        r, lo, hi, n = pooled(g, rng)
        rows.append({"product": prod, "point": point, "metric": metric,
                     "countries": g.iso3.nunique(), "n": n,
                     "r": r, "lo90": lo, "hi90": hi})
    p = pd.DataFrame(rows).round(2)
    p.to_csv(OUT / "pooled.csv", index=False)
    pd.set_option("display.width", 200)
    for prod, g in p.groupby("product"):
        t = g.pivot(index="metric", columns="point", values="r")
        end = g[g.point == g.point.max()].set_index("metric")
        t["90% range at end"] = end.lo90.astype(str) + " to " + \
            end.hi90.astype(str)
        t["n"] = end.n
        print(f"\n== {prod} ({g.countries.max()} countries)")
        print(t.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
