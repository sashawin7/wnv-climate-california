"""County size-group and region definitions for the county_size figures.

Reads the county-week table (read-only) and writes:
  county_size/county_definitions.csv   one row per county (58)
  county_size/DEFINITIONS.md           the same table plus the rules and checks

Rules
  Years:       MMWR years 2006-2025 (2026 is incomplete and excluded). All weeks of
               each year count toward annual totals.
  Population:  one value per county-year (the table repeats it on every week).
  Size group:  "Large" if the county's MEAN annual population over 2006-2025 is
               >= 250,000, otherwise "Small". One fixed group per county.
  Incidence:   pooled = total cases / total person-years x 100,000, where
               person-years = sum of the 20 annual populations.
  Region:      Snyder et al. 2020 3-region split, copied from
               visualizations/plot_statewide_and_3region.py (same lists as
               visualizations/plot_statewide_and_regional_incidence.py).

Run from anywhere:  python county_size/src/build_definitions.py
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE.parent
ROOT = OUT_DIR.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
CSV_OUT = OUT_DIR / "county_definitions.csv"
MD_OUT = OUT_DIR / "DEFINITIONS.md"

YEARS = (2006, 2025)
CUTOFF = 250_000
LARGE, SMALL = "Large", "Small"

# Snyder et al. 2020 regions, copied unchanged from
# visualizations/plot_statewide_and_3region.py. "Other California" = every other county.
CENTRAL_VALLEY = [
    "Butte", "Colusa", "Fresno", "Glenn", "Kern", "Kings", "Madera", "Merced",
    "Placer", "Sacramento", "San Joaquin", "Shasta", "Stanislaus", "Sutter",
    "Tehama", "Tulare", "Yolo", "Yuba",
]
SOUTHERN_CA = [
    "Imperial", "Los Angeles", "Orange", "Riverside", "San Bernardino",
    "San Diego", "Ventura",
]
OTHER = "Other California"
REGION_ORDER = ["Central Valley", "Southern California", OTHER]
EXPECTED_COUNTS = {"Central Valley": 18, "Southern California": 7, OTHER: 33}


def county_years() -> pd.DataFrame:
    """One row per county x MMWR year, 2006-2025: population and total cases."""
    df = pd.read_csv(DATA, usecols=["county", "mmwr_year", "mmwr_week", "wnv_cases",
                                    "population", "pop_carried_forward"])
    df = df[df["mmwr_year"].between(*YEARS)]

    if df["county"].nunique() != 58:
        raise SystemExit(f"Expected 58 counties, found {df['county'].nunique()}")
    if df[["wnv_cases", "population"]].isna().any().any():
        raise SystemExit("Missing cases or population in 2006-2025")
    if df.groupby(["county", "mmwr_year"])["population"].nunique().max() != 1:
        raise SystemExit("Population varies within a county-year")

    cy = (df.groupby(["county", "mmwr_year"], as_index=False)
            .agg(population=("population", "first"), cases=("wnv_cases", "sum"),
                 n_weeks=("mmwr_week", "size"),
                 pop_carried_forward=("pop_carried_forward", "any")))
    n_years = YEARS[1] - YEARS[0] + 1
    if (cy.groupby("county").size() != n_years).any():
        raise SystemExit("Some counties are missing years")
    if not cy["n_weeks"].isin([52, 53]).all():
        raise SystemExit("A county-year has an unexpected number of weeks")
    return cy


def region_lookup(counties) -> dict:
    listed = CENTRAL_VALLEY + SOUTHERN_CA
    missing = sorted(set(listed) - set(counties))
    if missing:
        raise SystemExit(f"Region counties not found in the data: {missing}")
    lookup = {c: "Central Valley" for c in CENTRAL_VALLEY}
    lookup |= {c: "Southern California" for c in SOUTHERN_CA}
    lookup |= {c: OTHER for c in counties if c not in lookup}
    counts = pd.Series(lookup).value_counts().to_dict()
    if counts != EXPECTED_COUNTS:
        raise SystemExit(f"Region counts {counts} != expected {EXPECTED_COUNTS}")
    return lookup


def county_table(cy: pd.DataFrame) -> pd.DataFrame:
    t = (cy.groupby("county", as_index=False)
           .agg(mean_population=("population", "mean"),
                min_population=("population", "min"),
                max_population=("population", "max"),
                person_years=("population", "sum"),
                total_cases=("cases", "sum")))
    t["size_group"] = (t["mean_population"] >= CUTOFF).map({True: LARGE, False: SMALL})
    t["region"] = t["county"].map(region_lookup(t["county"]))
    t["pooled_incidence_per100k_yr"] = t["total_cases"] / t["person_years"] * 1e5
    t["crosses_cutoff"] = (t["min_population"] < CUTOFF) & (t["max_population"] >= CUTOFF)
    t["size_group"] = pd.Categorical(t["size_group"], [LARGE, SMALL], ordered=True)
    t["region"] = pd.Categorical(t["region"], REGION_ORDER, ordered=True)
    return t.sort_values(["size_group", "mean_population"], ascending=[True, False])


def pooled(t: pd.DataFrame, by) -> pd.DataFrame:
    g = (t.groupby(by, observed=False)
          .agg(n_counties=("county", "size"), total_cases=("total_cases", "sum"),
               person_years=("person_years", "sum")))
    g["pooled_incidence_per100k_yr"] = g["total_cases"] / g["person_years"] * 1e5
    return g.astype({"n_counties": int, "total_cases": int, "person_years": int})


def fmt_int(x) -> str:
    return f"{x:,.0f}"


def write_markdown(t: pd.DataFrame, cy: pd.DataFrame) -> None:
    cross = t[t["crosses_cutoff"]]
    grid_n = pd.crosstab(t["size_group"], t["region"], margins=True, margins_name="Total")
    by_group = pooled(t, "size_group")
    by_cell = pooled(t, ["size_group", "region"])
    state = t["total_cases"].sum() / t["person_years"].sum() * 1e5

    L = []
    L.append("# County size groups and regions: definitions\n")
    L.append("Built by `county_size/src/build_definitions.py` from "
             "`data/processed/ca_wnv_weather_weekly.csv` (read-only). The same table is in "
             "`county_size/county_definitions.csv`.\n")

    L.append("## Rules\n")
    L.append("- **Years:** MMWR years 2006–2025. 2026 is incomplete and left out. "
             "All weeks of each year count toward the annual totals (52 or 53 weeks).")
    L.append("- **Population:** the table holds one Census population value per county per "
             "year (repeated on every week). None of the 2006–2025 values are carried forward.")
    L.append(f"- **Size group:** a county is **Large** if its *average* yearly population over "
             f"2006–2025 is {CUTOFF:,} or more, otherwise **Small**. Each county keeps one "
             "group for all years.")
    L.append("  - *Why this rule:* the code that made figures (a) and (b) is not in this repo "
             "(searched every folder and every git branch), so this is the proposed default, "
             "not a copy of their rule.")
    L.append("- **Pooled incidence:** total cases ÷ total person-years × 100,000, where "
             "person-years = the sum of the 20 yearly populations. This is the average "
             "annual cases per 100,000 residents. For a group, cases and person-years are "
             "summed over all its counties first, so big counties count in proportion to "
             "their size.")
    L.append("- **Region:** the Snyder et al. 2020 three-region split, copied unchanged from "
             "`visualizations/plot_statewide_and_3region.py` (the same lists appear in "
             "`visualizations/plot_statewide_and_regional_incidence.py`). Central Valley = 18 "
             "listed counties, Southern California = 7 listed counties, Other California = "
             "the remaining 33.\n")

    L.append("## Counties that cross 250,000 during 2006–2025\n")
    L.append("| County | Region | 2006 population | 2025 population | First year ≥ 250,000 | "
             "Average | Group under this rule |")
    L.append("|---|---|---:|---:|---:|---:|---|")
    for _, r in cross.iterrows():
        s = cy[cy["county"] == r["county"]].set_index("mmwr_year")["population"]
        first = int(s[s >= CUTOFF].index.min())
        L.append(f"| {r['county']} | {r['region']} | {fmt_int(s.loc[YEARS[0]])} | "
                 f"{fmt_int(s.loc[YEARS[1]])} | {first} | {fmt_int(r['mean_population'])} | "
                 f"{r['size_group']} |")
    L.append("")
    L.append("Merced was under 250,000 in 2006–2007 and Marin in 2006–2008; both are above "
             "it in every later year. Their 20-year averages are above 250,000, so this rule "
             "puts both in **Large** for all years. A rule using each year's own population "
             "would instead count them as Small for those first 2–3 years. Santa Cruz (lowest "
             "value 251,616) is the next closest and never drops below the cutoff. Marin's "
             "average (255,836) is the closest of any county to the cutoff.\n")

    L.append("## Counties by size group × region\n")
    L.append("| Size group | " + " | ".join(grid_n.columns) + " |")
    L.append("|---|" + "---:|" * len(grid_n.columns))
    for g, row in grid_n.iterrows():
        L.append(f"| {g} | " + " | ".join(str(v) for v in row) + " |")
    L.append("")

    L.append("## Pooled incidence by group (2006–2025)\n")
    L.append("| Group | Counties | Total cases | Person-years | Cases per 100,000 per year |")
    L.append("|---|---:|---:|---:|---:|")
    for g, r in by_group.iterrows():
        L.append(f"| {g} | {int(r['n_counties'])} | {fmt_int(r['total_cases'])} | "
                 f"{fmt_int(r['person_years'])} | {r['pooled_incidence_per100k_yr']:.2f} |")
    L.append(f"| Statewide | 58 | {fmt_int(t['total_cases'].sum())} | "
             f"{fmt_int(t['person_years'].sum())} | {state:.2f} |")
    L.append("")
    L.append("| Group | Region | Counties | Total cases | Cases per 100,000 per year |")
    L.append("|---|---|---:|---:|---:|")
    for (g, reg), r in by_cell.iterrows():
        L.append(f"| {g} | {reg} | {int(r['n_counties'])} | {fmt_int(r['total_cases'])} | "
                 f"{r['pooled_incidence_per100k_yr']:.2f} |")
    L.append("")

    L.append("## All 58 counties\n")
    L.append("Sorted by size group, then by average population (largest first).\n")
    L.append("| # | County | Size group | Region | Mean population | Total cases | "
             "Pooled incidence per 100,000 per year |")
    L.append("|---:|---|---|---|---:|---:|---:|")
    for i, (_, r) in enumerate(t.iterrows(), 1):
        mark = " †" if r["crosses_cutoff"] else ""
        L.append(f"| {i} | {r['county']}{mark} | {r['size_group']} | {r['region']} | "
                 f"{fmt_int(r['mean_population'])} | {fmt_int(r['total_cases'])} | "
                 f"{r['pooled_incidence_per100k_yr']:.2f} |")
    L.append("")
    L.append("† Population crosses 250,000 during 2006–2025 (see above).\n")

    MD_OUT.write_text("\n".join(L), encoding="utf-8")


def main() -> None:
    cy = county_years()
    t = county_table(cy)
    t.to_csv(CSV_OUT, index=False, float_format="%.4f")
    write_markdown(t, cy)
    print(f"Saved {CSV_OUT.relative_to(ROOT)} and {MD_OUT.relative_to(ROOT)}")
    print(pd.crosstab(t["size_group"], t["region"], margins=True))
    print(pooled(t, "size_group"))


if __name__ == "__main__":
    main()
