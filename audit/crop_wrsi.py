"""FEWS NET crop-specific WRSI (CHIRPS-ETOS) map files — product catalogue
and downloader for the V3 metric audit (SCOPING-V3.md).

The EWX timeseries API returns 500 for every regional `wrsi-*` product, so
these come as one zip per dekad from the USGS download tree. Each zip holds
0.1-degree GeoTIFFs: do (current WRSI), eo (projected end-of-season WRSI),
er (eo as % of median), dt (start-of-season dekad), dd (SOS anomaly),
dw (soil water index), dl (season progress).

Usage: python audit/crop_wrsi.py            # fetch the audit sample
"""
from __future__ import annotations

import pathlib
import sys
import time
import zipfile

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "wrsi_crop"          # gitignored
BASE = ("https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/fews/web/"
        "africa")
UA = {"User-Agent": "chirps-crop-monitor/0.1 (research)"}

# code: (label, url path, season dekads in order). A season is labelled by
# the calendar year it ENDS in; dekads before a year wrap belong to year-1.
PRODUCTS = {
    "sa": ("Southern Africa maize, Oct-May",
           "southern/dekadal/wrsi-chirps-etos/southern",
           list(range(28, 37)) + list(range(1, 16))),
    "ee": ("East Africa maize, Mar-Nov (long rains)",
           "east/dekadal/wrsi-chirps-etos/easte", list(range(7, 34))),
    "et": ("East Africa maize, Oct-Feb (short rains)",
           "east/dekadal/wrsi-chirps-etos/eastt",
           list(range(28, 37)) + list(range(1, 7))),
    "ek": ("East Africa grains/sorghum, Mar-Sep (belg)",
           "east/dekadal/wrsi-chirps-etos/eastk", list(range(7, 28))),
    "el": ("East Africa grains, Mar-Nov (long rains)",
           "east/dekadal/wrsi-chirps-etos/eastl", list(range(10, 34))),
    "wa": ("West Africa millet, May-Nov",
           "west/dekadal/wrsi-chirps-etos/west", list(range(13, 34))),
    # no crop-specific product covers the humid Gulf of Guinea coast
    # (southern Ghana, Benin): a window only, so the audit can test the
    # database candidates over those zones' major season
    "gm": ("Gulf of Guinea major season, Mar-Jul (no crop product)",
           None, list(range(7, 22))),
}
FRACTIONS = (0.2, 0.4, 0.6, 0.8, 1.0)   # audit sample points in a season
SEASONS = range(2002, 2027)


def sample_dekads(code: str) -> list[int]:
    dk = PRODUCTS[code][2]
    return [dk[min(len(dk) - 1, round(f * len(dk)) - 1)] for f in FRACTIONS]


def file_year(code: str, season: int, dekad: int) -> int:
    """Calendar year of a dekad in the season ending in `season`."""
    dk = PRODUCTS[code][2]
    wraps = dk[0] > dk[-1]
    return season - 1 if wraps and dekad >= dk[0] else season


def path_for(code: str, season: int, dekad: int) -> pathlib.Path:
    y = file_year(code, season, dekad)
    return RAW / code / f"w{y}{dekad:02d}{code}.zip"


def fetch(code: str, season: int, dekad: int) -> str:
    out = path_for(code, season, dekad)
    if out.exists() and zipfile.is_zipfile(out):
        return "have"
    out.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BASE}/{PRODUCTS[code][1]}/downloads/dekadal/{out.name}"
    r = requests.get(url, headers=UA, timeout=120)
    time.sleep(1)                       # sequential and polite
    if r.status_code != 200:
        return f"http {r.status_code}"
    out.write_bytes(r.content)
    return "ok" if zipfile.is_zipfile(out) else "not a zip"


def main() -> int:
    bad = 0
    for code in PRODUCTS:
        if PRODUCTS[code][1] is None:
            continue
        for season in SEASONS:
            for dekad in sample_dekads(code):
                res = fetch(code, season, dekad)
                if res not in ("ok", "have"):
                    bad += 1
                    print(f"{code} {season} d{dekad:02d}: {res}", flush=True)
        print(f"{code}: done (sample dekads {sample_dekads(code)})",
              flush=True)
    print(f"finished, {bad} missing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
