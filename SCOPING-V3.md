# V3 scope — a crop-stress map of sub-Saharan Africa

Scoped 26 Dec 2026. Status: phase 1 (metric audit) started; results in
`AUDIT-WRSI-METRIC.md`.

## 1. What the tool becomes

One page: a map of sub-Saharan Africa with the staple crop zones shaded by
crop stress, a legend, the data date, and a panel that opens when a zone is
clicked. Nothing else on the page.

The current Streamlit app (2,600 lines: risk board, flood watch, hydro,
CPI impulse, country tabs) is not rewritten. It keeps running unchanged
until a decision is made on what, if anything, moves across.

## 2. The metric question (phase 1)

The map is only as good as the number behind the shading, and the Oct–Nov
2026 work says the current number is not right everywhere:

- The feed is the FEWS NET **Landscape WRSI**, a generic-crop model.
- Its early-season readings had no skill for the season outcome
  (hence the 60-day gate, which left most of the map "early season" for
  two months of each season).
- In southern Africa the **maize-specific WRSI** tracked national yields
  better (r 0.39 vs 0.23 for the reading the CPI model uses).
- Crop-specific WRSI exists for more regions than first thought. The
  product documentation lists:

  | Code | Crop | Season |
  |---|---|---|
  | SA | Maize | Southern Africa, Oct–May |
  | EE | Maize | East Africa, Mar–Nov (long rains) |
  | ET | Maize | East Africa, Oct–Feb (short rains) |
  | EK | Grains (sorghum) | East Africa, Mar–Sep (belg) |
  | EL | Grains | East Africa, Mar–Nov (long rains) |
  | WA | Millet | West Africa, May–Nov |

- Each dekad's file carries layers built for the early-season problem:
  `eo` (projected end-of-season WRSI: the season so far completed with
  average weather), `er` (that projection as % of median) and `dt`/`dd`
  (start-of-season dekad and its anomaly).

**Audit design.** For every staple zone and season:

1. *Coverage*: which crop-specific products have valid pixels over the
   zone.
2. *Skill*: correlation of each candidate with detrended yield, at
   several points in the season (so we learn when a signal becomes
   usable, not only whether it works at harvest). Candidates:
   crop-specific WRSI (current and projected), Landscape WRSI, seasonal
   rainfall, root-zone soil moisture, start-of-season delay.
3. *Assignment*: each zone gets the best-supported metric, or
   "not monitored" if nothing shows skill. No zone is shaded with a
   number we cannot defend.
4. *Thresholds*: cut-offs set per metric so a stress class means the same
   thing everywhere (e.g. "severe" = the level historically associated
   with a 1-in-5 bad harvest).

**Known limits of the audit.** Yield data is national and annual
(FAOSTAT, USDA PSD), so zones are validated through a production-weighted
national index, and a second season in a bimodal country (Kenya short
rains, Uganda second season) cannot be validated separately. About 25
seasons per country: single-country correlations carry roughly ±0.2.

## 3. Shading

One stress scale across the map whatever metric feeds a zone:
normal · watch · stressed · severe, plus "season not started" and
"off-season". Early in a season the zone shows planting delay rather
than a blank.

## 4. Architecture

```
Mac mini (cron, unchanged)          GitHub               Render
ingest → compute → export  ──push──▶ repo  ──auto-deploy──▶ static site
                    └ site/data/*.json (zones + values + history)
```

- **Static site on Render**, not Streamlit: free tier, no cold start,
  a few hundred KB of data instead of a 74 MB database.
- Front end: one HTML page, MapLibre GL for the map, no build step
  unless it earns one.
- The mini gains one ingest step (crop-specific WRSI map files, about
  0.6 MB per region per dekad) and one export step (JSON for the site).

## 5. Cut from the new tool

Flood watch, hydro (including Kariba), the ENSO/IOD board, the CPI
impulse, export belts, status emails. All stay in the old app for now.

## 6. Phases

1. **Metric audit** — coverage, skill, assignment, thresholds.
2. **Pipeline** — ingest crop-specific files on the mini; compute the
   per-zone stress class and history; export JSON.
3. **Front end** — map, shading, click panel.
4. **Render deploy**; then decide the old app's future.

## 7. Decisions — assumed until changed

| # | Decision | Assumed |
|---|---|---|
| 1 | Coverage | The 15 current countries. SSA-wide is cheap on data but needs zone validation; revisit after the audit. |
| 2 | Shading unit | One colour per zone. Pixel-level (10 km grid masked to cropland) is a later option. |
| 3 | Click panel | This season's stress curve vs normal and the worst past seasons; rainfall to date; planting date vs normal. |
| 4 | Access | Public link (Render static sites have no login). |
| 5 | Cut list | As in section 5. |
