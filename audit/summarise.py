"""Summarise audit/results/skill.csv into a per-country metric assignment.

A metric is 'supported' for a (country, commodity, product season) when
its end-of-season correlation with detrended yield is >= R_MIN and the
year-on-year check agrees in sign and is >= RDIFF_MIN. With ~23 seasons,
r = 0.35 is roughly the one-sided 5% level, so this is a screen, not proof.

Usage: python audit/summarise.py
"""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd

OUT = pathlib.Path(__file__).resolve().parent / "results"
R_MIN, RDIFF_MIN = 0.35, 0.20
SEASON = {"sa": "Oct-May", "ee": "Mar-Nov", "et": "Oct-Feb",
          "ek": "Mar-Sep", "el": "Mar-Nov (grains)", "wa": "May-Nov",
          "gm": "Mar-Jul (no crop product)"}


def main() -> int:
    sk = pd.read_csv(OUT / "skill.csv")
    end = sk[sk.frac == 1.0].set_index(
        ["iso3", "commodity", "product", "metric"])
    by_frac = sk.pivot_table(index=["iso3", "commodity", "product", "metric"],
                             columns="frac", values="r")
    rows = []
    for (iso, com, prod), g in end.groupby(level=[0, 1, 2]):
        g = g.droplevel([0, 1, 2])
        ok = g[(g.r >= R_MIN) & (g.r_diff >= RDIFF_MIN)]
        best = ok.r.idxmax() if len(ok) else None
        # earliest sample point at which the chosen metric already clears
        # the bar (how early in the season it is usable)
        early = None
        if best:
            f = by_frac.loc[(iso, com, prod, best)]
            hit = f[f >= R_MIN]
            early = hit.index.min() if len(hit) else None
        top = g.r.idxmax()
        rows.append({
            "iso3": iso, "commodity": com, "product": prod,
            "season": SEASON[prod], "n": int(g.n.max()),
            "zones": int(g.zones.max()), "share": g.share.max(),
            "assigned": best or "none",
            "r_end": round(g.r[best], 2) if best else np.nan,
            "r_diff": round(g.r_diff[best], 2) if best else np.nan,
            "usable_from": early,
            "best_unsupported": None if best else
            f"{top} {g.r[top]:.2f}/{g.r_diff[top]:.2f}",
            **{m: round(g.r.get(m, np.nan), 2) for m in
               ("crop_do", "crop_eo", "crop_er", "land_pctm", "rain",
                "soil", "sos")}})
    a = pd.DataFrame(rows)
    a.to_csv(OUT / "assignment.csv", index=False)
    pd.set_option("display.width", 250)
    print(a.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
