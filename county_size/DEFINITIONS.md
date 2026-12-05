# County size groups and regions: definitions

Built by `county_size/src/build_definitions.py` from `data/processed/ca_wnv_weather_weekly.csv` (read-only). The same table is in `county_size/county_definitions.csv`.

## Rules

- **Years:** MMWR years 2006–2025. 2026 is incomplete and left out. All weeks of each year count toward the annual totals (52 or 53 weeks).
- **Population:** the table holds one Census population value per county per year (repeated on every week). None of the 2006–2025 values are carried forward.
- **Size group:** a county is **Large** if its *average* yearly population over 2006–2025 is 250,000 or more, otherwise **Small**. Each county keeps one group for all years.
  - *Why this rule:* the code that made figures (a) and (b) is not in this repo (searched every folder and every git branch), so this is the proposed default, not a copy of their rule.
- **Pooled incidence:** total cases ÷ total person-years × 100,000, where person-years = the sum of the 20 yearly populations. This is the average annual cases per 100,000 residents. For a group, cases and person-years are summed over all its counties first, so big counties count in proportion to their size.
- **Region:** the Snyder et al. 2020 three-region split, copied unchanged from `visualizations/plot_statewide_and_3region.py` (the same lists appear in `visualizations/plot_statewide_and_regional_incidence.py`). Central Valley = 18 listed counties, Southern California = 7 listed counties, Other California = the remaining 33.

## Counties that cross 250,000 during 2006–2025

| County | Region | 2006 population | 2025 population | First year ≥ 250,000 | Average | Group under this rule |
|---|---|---:|---:|---:|---:|---|
| Merced | Central Valley | 245,338 | 297,260 | 2008 | 270,284 | Large |
| Marin | Other California | 244,580 | 253,694 | 2009 | 255,836 | Large |

Merced was under 250,000 in 2006–2007 and Marin in 2006–2008; both are above it in every later year. Their 20-year averages are above 250,000, so this rule puts both in **Large** for all years. A rule using each year's own population would instead count them as Small for those first 2–3 years. Santa Cruz (lowest value 251,616) is the next closest and never drops below the cutoff. Marin's average (255,836) is the closest of any county to the cutoff.

## Counties by size group × region

| Size group | Central Valley | Southern California | Other California | Total |
|---|---:|---:|---:|---:|
| Large | 8 | 6 | 12 | 26 |
| Small | 10 | 1 | 21 | 32 |
| Total | 18 | 7 | 33 | 58 |

## Pooled incidence by group (2006–2025)

| Group | Counties | Total cases | Person-years | Cases per 100,000 per year |
|---|---:|---:|---:|---:|
| Large | 26 | 5,562 | 717,816,533 | 0.77 |
| Small | 32 | 956 | 49,735,604 | 1.92 |
| Statewide | 58 | 6,518 | 767,552,137 | 0.85 |

| Group | Region | Counties | Total cases | Cases per 100,000 per year |
|---|---|---:|---:|---:|
| Large | Central Valley | 8 | 1,977 | 1.73 |
| Large | Southern California | 6 | 3,381 | 0.79 |
| Large | Other California | 12 | 204 | 0.12 |
| Small | Central Valley | 10 | 878 | 3.66 |
| Small | Southern California | 1 | 14 | 0.40 |
| Small | Other California | 21 | 64 | 0.29 |

## All 58 counties

Sorted by size group, then by average population (largest first).

| # | County | Size group | Region | Mean population | Total cases | Pooled incidence per 100,000 per year |
|---:|---|---|---|---:|---:|---:|
| 1 | Los Angeles | Large | Southern California | 9,883,888 | 1,905 | 0.96 |
| 2 | San Diego | Large | Southern California | 3,207,633 | 143 | 0.22 |
| 3 | Orange | Large | Southern California | 3,098,981 | 625 | 1.01 |
| 4 | Riverside | Large | Southern California | 2,331,129 | 392 | 0.84 |
| 5 | San Bernardino | Large | Southern California | 2,114,646 | 283 | 0.67 |
| 6 | Santa Clara | Large | Other California | 1,856,968 | 46 | 0.12 |
| 7 | Alameda | Large | Other California | 1,590,242 | 9 | 0.03 |
| 8 | Sacramento | Large | Central Valley | 1,499,967 | 249 | 0.83 |
| 9 | Contra Costa | Large | Other California | 1,108,577 | 76 | 0.34 |
| 10 | Fresno | Large | Central Valley | 969,600 | 349 | 1.80 |
| 11 | Kern | Large | Central Valley | 872,791 | 484 | 2.77 |
| 12 | Ventura | Large | Southern California | 831,743 | 33 | 0.20 |
| 13 | San Francisco | Large | Other California | 831,013 | 4 | 0.02 |
| 14 | San Mateo | Large | Other California | 739,231 | 5 | 0.03 |
| 15 | San Joaquin | Large | Central Valley | 734,871 | 167 | 1.14 |
| 16 | Stanislaus | Large | Central Valley | 533,998 | 353 | 3.31 |
| 17 | Sonoma | Large | Other California | 487,278 | 3 | 0.03 |
| 18 | Tulare | Large | Central Valley | 456,819 | 213 | 2.33 |
| 19 | Santa Barbara | Large | Other California | 434,463 | 5 | 0.06 |
| 20 | Solano | Large | Other California | 433,160 | 36 | 0.42 |
| 21 | Monterey | Large | Other California | 425,824 | 7 | 0.08 |
| 22 | Placer | Large | Central Valley | 380,077 | 81 | 1.07 |
| 23 | San Luis Obispo | Large | Other California | 276,442 | 7 | 0.13 |
| 24 | Merced † | Large | Central Valley | 270,284 | 81 | 1.50 |
| 25 | Santa Cruz | Large | Other California | 265,365 | 2 | 0.04 |
| 26 | Marin † | Large | Other California | 255,836 | 4 | 0.08 |
| 27 | Butte | Small | Central Valley | 217,833 | 262 | 6.01 |
| 28 | Yolo | Small | Central Valley | 210,650 | 161 | 3.82 |
| 29 | El Dorado | Small | Other California | 185,974 | 12 | 0.32 |
| 30 | Shasta | Small | Central Valley | 179,114 | 37 | 1.03 |
| 31 | Imperial | Small | Southern California | 176,500 | 14 | 0.40 |
| 32 | Madera | Small | Central Valley | 154,747 | 57 | 1.84 |
| 33 | Kings | Small | Central Valley | 151,491 | 79 | 2.61 |
| 34 | Napa | Small | Other California | 136,589 | 4 | 0.15 |
| 35 | Humboldt | Small | Other California | 134,467 | 1 | 0.04 |
| 36 | Nevada | Small | Other California | 99,742 | 6 | 0.30 |
| 37 | Sutter | Small | Central Valley | 95,950 | 70 | 3.65 |
| 38 | Mendocino | Small | Other California | 88,101 | 5 | 0.28 |
| 39 | Yuba | Small | Central Valley | 77,020 | 62 | 4.02 |
| 40 | Lake | Small | Other California | 65,397 | 16 | 1.22 |
| 41 | Tehama | Small | Central Valley | 63,781 | 42 | 3.29 |
| 42 | San Benito | Small | Other California | 60,437 | 0 | 0.00 |
| 43 | Tuolumne | Small | Other California | 54,650 | 3 | 0.27 |
| 44 | Calaveras | Small | Other California | 45,744 | 3 | 0.33 |
| 45 | Siskiyou | Small | Other California | 43,785 | 3 | 0.34 |
| 46 | Amador | Small | Other California | 39,022 | 4 | 0.51 |
| 47 | Lassen | Small | Other California | 32,064 | 0 | 0.00 |
| 48 | Glenn | Small | Central Valley | 28,077 | 86 | 15.32 |
| 49 | Del Norte | Small | Other California | 27,669 | 0 | 0.00 |
| 50 | Colusa | Small | Central Valley | 21,476 | 22 | 5.12 |
| 51 | Plumas | Small | Other California | 19,391 | 0 | 0.00 |
| 52 | Inyo | Small | Other California | 18,329 | 4 | 1.09 |
| 53 | Mariposa | Small | Other California | 17,622 | 0 | 0.00 |
| 54 | Trinity | Small | Other California | 14,045 | 0 | 0.00 |
| 55 | Mono | Small | Other California | 13,787 | 1 | 0.36 |
| 56 | Modoc | Small | Other California | 9,056 | 2 | 1.10 |
| 57 | Sierra | Small | Other California | 3,137 | 0 | 0.00 |
| 58 | Alpine | Small | Other California | 1,136 | 0 | 0.00 |

† Population crosses 250,000 during 2006–2025 (see above).
