# Metric audit — is WRSI the right stress metric for each staple zone?

Run 26 Dec 2026 for SCOPING-V3.md phase 1. Code in `audit/`, outputs in
`audit/results/`. Status: coverage and skill done; thresholds not started
(they depend on the metric decision in section 6).

## 1. Summary

- **Crop-specific WRSI is the best single metric where it can be tested**,
  and the current feed (Landscape WRSI read at the end of our season
  window) is the worst way to read WRSI: its skill peaks in mid to late
  season and decays to about zero by the window's end.
- **Skill is validated for under half the map.** Southern Africa maize
  and Kenya's long rains hold up. Ethiopia, Uganda, Rwanda, Nigeria,
  Madagascar and every second season show no measurable skill from any
  metric — which may be the metric, or may be that national yield data
  cannot see it.
- **No metric reads the first half of a season in southern Africa.**
  Projected end-of-season WRSI and planting delay do not fix the
  early-season gap. Kenya's long rains are the exception (usable from
  about 40% of the season).
- **12 zones have no crop-specific product and no skill from anything
  else**: southern Ghana and all of Benin except Borgou.

## 2. Method

Candidates: crop-specific WRSI (current `do` with no-start pixels counted
as failed, projected `eo`, projection as % of median `er`), start-of-season
anomaly, Landscape WRSI % of median, season-to-date CHIRPS rainfall,
FLDAS root-zone soil moisture.

Test: for each country and season, a production-weighted national index
of each candidate, at five points in the season (20/40/60/80/100%),
correlated with FAOSTAT national yield as % deviation from a linear trend,
2002–2024 (23 seasons). A year-on-year-change correlation is the check
that the result does not depend on the detrending. "Supported" = r ≥ 0.35
at season end and year-on-year r ≥ 0.20. Pooled regional figures
standardise within country and resample whole seasons.

Sample: 750 crop-specific map files (6 products × 25 seasons × 5 points).

## 3. Coverage

77 of 89 staple zones have a crop-specific product over at least half
their area.

| Product | Zones covered |
|---|---|
| Southern maize, Oct–May | All of ZAF, ZMB, ZWE, MWI, MOZ, MDG; unimodal Tanzania (incl. Mwanza, Geita, Simiyu, Shinyanga, which our config treats as bimodal) |
| East maize, Mar–Nov | Kenya, Uganda, Rwanda, Ethiopia (58–75%), northern Tanzania |
| East grains, Mar–Nov | Same footprint, fuller in Ethiopia and western Kenya |
| East maize, Oct–Feb | Kenya, Rwanda, eastern Uganda, northern Tanzania |
| East belg, Mar–Sep | Ethiopia only, partial (35–50%) |
| West millet, May–Nov | Northern Nigeria, northern Ghana, Savanes (CIV) |
| None | gha_ashanti, gha_eastern, gha_brong_ahafo, gha_volta; all Benin zones |

## 4. Skill by country (end of season, r with detrended yield)

| Country · season | Zones (share of national crop) | Crop WRSI | Landscape | Rain | Soil | Verdict |
|---|---|---|---|---|---|---|
| South Africa · Oct–May | 4 (65%) | **0.62** (% of median) | 0.10 | 0.61 | 0.38 | Supported, from 40% of season |
| Zambia · Oct–May | 4 (21%) | **0.58** | 0.22 | 0.31 | 0.35 | Supported, from 60% |
| Kenya · long rains | 12 (61%) | **0.50** | −0.01 | 0.41 | 0.26 | Supported, from 40% |
| Malawi · Oct–May | 2 (93%) | **0.42** | 0.07 | 0.28 | 0.22 | Supported, from 80% |
| N Tanzania · long rains | 3 (12%) | 0.39 | 0.37 | 0.28 | 0.34 | Supported, but zones are 12% of the crop |
| Mozambique · Oct–May | 7 (99%) | 0.20 | **0.48** | 0.20 | 0.38 | Landscape only |
| Zimbabwe · Oct–May | 6 (53%) | 0.22 | 0.19 | 0.24 | **0.48** | Soil moisture only |
| N Ghana · May–Nov | 3 (46%) | 0.28 | 0.17 | **0.46** | 0.25 | Rainfall only |
| Tanzania unimodal · Oct–May | 11 (59%) | 0.32 | 0.24 | 0.12 | 0.20 | Just short (year-on-year 0.51) |
| Ethiopia maize · Mar–Nov | 2 (38%) | 0.23 | 0.18 | 0.15 | 0.15 | None |
| Ethiopia wheat | 2 (17%) | −0.07 | 0.06 | −0.34 | −0.28 | None |
| Uganda · first season | 3 (52%) | 0.00 | 0.10 | −0.16 | 0.07 | None |
| Rwanda sorghum · season B | 4 (100%) | 0.14 | 0.21 | 0.22 | 0.12 | None (onset anomaly 0.36, marginal) |
| N Nigeria · May–Nov | 8 (44%) | −0.16 | 0.27 | −0.13 | 0.23 | None |
| Madagascar · Oct–May | 4 (33%) | −0.06 | −0.04 | −0.08 | −0.06 | None |
| Savanes (CIV) rice | 1 (8%) | 0.07 | 0.11 | −0.05 | 0.22 | None |
| Benin · Mar–Jul | 8 (61%) | n/a | 0.01 | −0.14 | −0.15 | None |
| S Ghana · Mar–Jul | 4 (25%) | n/a | −0.02 | 0.00 | 0.27 | None |
| All short-rains / second seasons | — | 0.0–0.2 | ≈0 | ≈0 | ≈0 | Not testable on annual national yield |

Pooled by region, season end (90% range from resampling years):

| Region | Crop WRSI | Landscape | Rain | Soil |
|---|---|---|---|---|
| Southern Africa, 7 groups | 0.32 (0.19–0.45) | 0.18 (0.05–0.30) | 0.24 | 0.28 |
| East Africa long rains, 5 | 0.20 (0.06–0.33) | 0.15 (0.04–0.25) | 0.09 | 0.11 |
| East Africa short rains, 4 | 0.01 | 0.03 | 0.02 | 0.05 |
| West Africa, 3 | 0.06 | 0.18 (0.01–0.34) | 0.09 | 0.24 |

## 5. Timing

Correlation by point in the season, selected:

| | 20% | 40% | 60% | 80% | 100% |
|---|---|---|---|---|---|
| Southern pooled, crop WRSI % of median | 0.06 | 0.01 | 0.20 | 0.31 | 0.32 |
| Southern pooled, Landscape | −0.05 | 0.00 | 0.21 | 0.36 | 0.18 |
| Kenya long rains, crop WRSI | 0.34 | 0.51 | 0.50 | 0.50 | 0.50 |
| Kenya long rains, Landscape | 0.27 | 0.49 | 0.19 | 0.04 | −0.01 |
| South Africa, Landscape | 0.10 | 0.44 | 0.67 | 0.47 | 0.10 |

Two readings:

- Landscape WRSI is not useless; it is being read at the wrong time. It
  matches crop-specific WRSI in mid-season and then decays, because our
  window runs past the point where its modelled season ends. The
  crop-specific product freezes at season end, so it holds its value.
- In southern Africa nothing has skill before about 60% of the season
  (late January). That is a property of the season, not of the metric.

## 6. Decision needed: one metric or best-per-country?

**Recommended: crop-specific WRSI everywhere it exists, one metric.**

- It is the best or joint-best pooled metric in the two regions where
  anything is testable, and FEWS NET's operational crop-monitoring
  product.
- Picking the best of seven candidates per country on 23 seasons is
  overfitting: Mozambique's Landscape and Zimbabwe's soil-moisture wins
  are as likely noise as signal.
- It keeps the map explainable: one number, one scale.

The map then carries three honest tiers:

| Tier | Zones | Shown as |
|---|---|---|
| Validated | ZAF, ZMB, MWI, Kenya long rains, N Tanzania long rains (+ MOZ, ZWE on the pooled regional result) | Full shading |
| Covered, not validated | Ethiopia, Uganda, Rwanda, N Nigeria, N Ghana, Savanes, Madagascar, unimodal Tanzania, all second seasons | Shaded, marked "indicative" |
| No product, no skill | Benin, southern Ghana | Dropped, or outline only |

## 7. Limits

- National, annual yields only. A zone-level metric is being judged by a
  country-level outcome; second seasons cannot be judged at all.
- "None" means no measurable skill, not proven absence. Where yields are
  only partly official (Ethiopia 65%, Madagascar 43%, Côte d'Ivoire 48%
  of years) or zones cover a small share of the crop (Zambia 21%,
  N Tanzania 12%), the test is weak in both directions.
- One yield source. USDA PSD was unreachable on the day; it should be
  added as a second outcome series.
- 23 seasons: a single-country r carries roughly ±0.2.
- Five sample points per season, not every dekad.

## 8. Next

1. Metric decision (section 6).
2. Thresholds: cut-offs on the chosen metric tied to historical bad
   harvests, so a class means the same thing in every zone.
3. Second outcome series (USDA PSD; sub-national yields where published,
   e.g. South Africa by province).
4. Fix the zone calendar the audit exposed: FEWS NET treats Mwanza, Geita,
   Simiyu and Shinyanga as unimodal Oct–May, our config as bimodal.
