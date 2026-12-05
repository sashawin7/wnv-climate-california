"""Regional time series of weekly WNV cases and same-week weather, California.

Reads the county-week table built by src/build_dataset.py, groups the 58 counties
into 6 regions, aggregates to region-week, and draws two 3x2 figures:

  1. regional_timeseries_cases_weather.png         - every week, 2006 onward
  2. regional_timeseries_cases_weather_season.png  - MMWR weeks 18-44 only, with
                                                     gaps between seasons

Each panel shows weekly total cases (gray bars, left axis, own scale per panel)
and average temperature, precipitation and specific humidity (lines, right axis)
as z-scores against one statewide baseline: the mean and SD of each variable over
ALL region-weeks pooled. That puts every region on the same scale, so the right
axis has the same limits in all six panels.

No lags: weather is plotted in the same week as the cases.

Outputs (written next to this script):
  regional_timeseries_cases_weather.png
  regional_timeseries_cases_weather_season.png
  region_week_cases_weather.csv

Run from anywhere:  python visualizations/plot_regional_timeseries.py
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"

PNG_ALL = OUT_DIR / "regional_timeseries_cases_weather.png"
PNG_SEASON = OUT_DIR / "regional_timeseries_cases_weather_season.png"
CSV_OUT = OUT_DIR / "region_week_cases_weather.csv"

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
SEASON_WEEKS = (18, 44)  # MMWR weeks kept in the season-only figure (inclusive)

# Columns in the county-week table
COUNTY, YEAR, WEEK, DATE, NDAYS = "county", "mmwr_year", "mmwr_week", "week_start", "n_days"
CASES = "wnv_cases"
WEATHER = {  # column -> legend label (with units of the raw variable)
    "tavg": "Avg temperature (°C)",
    "prcp_total": "Precipitation (mm/week)",
    "sph": "Specific humidity (kg/kg)",
}

# Region definitions: all 58 counties, each in exactly one region.
REGIONS = {
    "Central Coast": [
        "Alameda", "Contra Costa", "Monterey", "San Benito", "San Francisco",
        "San Luis Obispo", "San Mateo", "Santa Clara", "Santa Cruz",
    ],
    "Central Valley": [
        "Amador", "Calaveras", "Fresno", "Kern", "Kings", "Madera", "Mariposa",
        "Merced", "Placer", "Sacramento", "San Joaquin", "Stanislaus", "Tulare",
        "Tuolumne",
    ],
    "North Central": [
        "Alpine", "Butte", "Colusa", "El Dorado", "Glenn", "Lassen", "Modoc", "Mono",
        "Nevada", "Plumas", "Shasta", "Sierra", "Siskiyou", "Sutter", "Tehama",
        "Yolo", "Yuba",
    ],
    "North Coast": [
        "Del Norte", "Humboldt", "Lake", "Marin", "Mendocino", "Napa", "Solano",
        "Sonoma", "Trinity",
    ],
    "South Coast": [
        "Los Angeles", "Orange", "San Diego", "Santa Barbara", "Ventura",
    ],
    "Southeast Desert/Inland Empire": [
        "Imperial", "Inyo", "Riverside", "San Bernardino",
    ],
}

# Colors. Cases are a neutral gray so they don't compete with the weather lines.
# The three weather colors are the first three slots of a colorblind-safe
# categorical palette (they stay distinguishable under common color-vision
# deficiencies), and each variable keeps the same color in every panel.
CASE_COLOR = "#9a9893"
LINE_STYLE = {
    "tavg":       dict(color="#eb6834", lw=0.8, alpha=0.95, zorder=3),  # orange
    "prcp_total": dict(color="#2a78d6", lw=0.5, alpha=0.45, zorder=2),  # blue, thin + see-through
    "sph":        dict(color="#1baf7a", lw=0.8, alpha=0.95, zorder=3),  # aqua
}
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"


# ---------------------------------------------------------------------------
# 1. Load and clean
# ---------------------------------------------------------------------------
def normalize_county(name: str) -> str:
    """Tidy a county name: trim/collapse spaces, title case, drop a 'County' suffix."""
    name = " ".join(str(name).split())
    if name.lower().endswith(" county"):
        name = name[: -len(" county")]
    return name.title()


def load_county_weeks() -> pd.DataFrame:
    cols = [COUNTY, YEAR, WEEK, DATE, NDAYS, CASES, *WEATHER]
    df = pd.read_csv(DATA, usecols=cols, parse_dates=[DATE])

    # Partial weeks (fewer than 7 days of weather) understate weekly precipitation
    # totals, so drop them and say which ones went.
    partial = df[df[NDAYS] < 7]
    if len(partial):
        weeks = partial.groupby(DATE)[NDAYS].agg(["min", "size"])
        print(f"NOTE: dropping {len(partial)} county-week rows with n_days < 7:")
        for d, r in weeks.iterrows():
            print(f"  week starting {d:%Y-%m-%d}: {r['size']} counties, {r['min']} days of data")
    return df[df[NDAYS] >= 7].copy()


# ---------------------------------------------------------------------------
# 2. Map counties to regions (and check every county matches)
# ---------------------------------------------------------------------------
def add_region(df: pd.DataFrame) -> pd.DataFrame:
    county_to_region = {c: r for r, cs in REGIONS.items() for c in cs}

    # The region list itself must cover 58 distinct counties.
    all_listed = [c for cs in REGIONS.values() for c in cs]
    assert len(all_listed) == 58 == len(set(all_listed)), "region lists must name 58 distinct counties"

    names = pd.Series(df[COUNTY].unique())
    exact = names[names.isin(county_to_region)]
    mismatched = names[~names.isin(county_to_region)]

    # Names that only match after tidying (spacing, case, "County" suffix): show and fix.
    fixes = {}
    for raw in mismatched:
        fixed = normalize_county(raw)
        if fixed in county_to_region:
            fixes[raw] = fixed
    if fixes:
        print("County names fixed before mapping:")
        for raw, fixed in fixes.items():
            print(f"  {raw!r} -> {fixed!r}")
        df[COUNTY] = df[COUNTY].replace(fixes)

    # Anything still unmatched is an error: stop instead of dropping it.
    unmatched = sorted(set(mismatched) - set(fixes))
    if unmatched:
        raise SystemExit(f"County names with no region (fix REGIONS or the data): {unmatched}")

    # Every listed county must appear in the data.
    missing = sorted(set(county_to_region) - set(df[COUNTY]))
    if missing:
        raise SystemExit(f"Counties in REGIONS but not in the data: {missing}")

    print(f"County check: {len(exact)} names matched exactly, {len(fixes)} fixed, "
          f"all 58 counties mapped to a region.")
    df["region"] = df[COUNTY].map(county_to_region)
    return df


# ---------------------------------------------------------------------------
# 3. Aggregate to region-week and standardize against a statewide baseline
# ---------------------------------------------------------------------------
def aggregate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    agg = (
        df.groupby(["region", DATE, YEAR, WEEK], as_index=False)
        .agg(
            n_counties=(COUNTY, "nunique"),
            wnv_cases=(CASES, "sum"),            # cases: SUM over the region's counties
            **{v: (v, "mean") for v in WEATHER},  # weather: unweighted MEAN over counties
        )
        .sort_values(["region", DATE])
    )

    # Each region-week should include all of the region's counties.
    expected = agg["region"].map({r: len(cs) for r, cs in REGIONS.items()})
    short = agg[agg["n_counties"] != expected]
    if len(short):
        print(f"WARNING: {len(short)} region-weeks are missing counties:")
        print(short[["region", DATE, "n_counties"]].to_string(index=False))

    # Statewide z-scores: one mean and SD per variable, from ALL region-weeks pooled.
    print("\nStatewide baseline (all region-weeks pooled, n = %d):" % len(agg))
    baseline = []
    for v in WEATHER:
        mu, sd = agg[v].mean(), agg[v].std(ddof=1)
        agg[f"{v}_z"] = (agg[v] - mu) / sd
        baseline.append({"variable": v, "mean": mu, "sd": sd})
        print(f"  {v:<11} mean = {mu:.6g}   SD = {sd:.6g}   ({WEATHER[v]})")
    return agg, pd.DataFrame(baseline)


# ---------------------------------------------------------------------------
# 4. Plot
# ---------------------------------------------------------------------------
def shared_z_limits(agg: pd.DataFrame) -> tuple[float, float]:
    """One set of right-axis limits for all panels: the full z range, padded."""
    z = agg[[f"{v}_z" for v in WEATHER]].to_numpy()
    lo, hi = np.nanmin(z), np.nanmax(z)
    pad = 0.04 * (hi - lo)
    return lo - pad, hi + pad


def season_only(agg: pd.DataFrame) -> pd.DataFrame:
    """Keep MMWR weeks 18-44. Off-season weeks become NaN so lines and bars break
    between seasons instead of joining October to the next May."""
    lo, hi = SEASON_WEEKS
    out = agg.copy()
    off = ~out[WEEK].between(lo, hi)
    out.loc[off, ["wnv_cases", *WEATHER, *[f"{v}_z" for v in WEATHER]]] = np.nan
    return out


def draw(agg: pd.DataFrame, out_png: Path, subtitle: str) -> None:
    zlim = shared_z_limits(agg)
    xmin, xmax = agg[DATE].min(), agg[DATE].max() + pd.Timedelta(days=7)

    fig, axes = plt.subplots(3, 2, figsize=(16, 11), sharex=True)
    fig.subplots_adjust(left=0.055, right=0.945, top=0.875, bottom=0.05,
                        hspace=0.32, wspace=0.30)

    for ax, region in zip(axes.flat, REGIONS):
        d = agg[agg["region"] == region]
        n = len(REGIONS[region])

        # --- left axis: weekly total cases, own scale per panel -------------
        ax.bar(d[DATE], d["wnv_cases"], width=7, align="edge",
               color=CASE_COLOR, linewidth=0, zorder=1)
        ax.set_ylim(0, max(1, np.nanmax(d["wnv_cases"])) * 1.08)
        ax.set_ylabel("Weekly WNV cases", color=TEXT_MUTED, fontsize=9)
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=5, integer=True))
        ax.tick_params(axis="y", labelsize=8, colors=TEXT_MUTED)
        ax.set_title(f"{region} ({n} counties)", loc="left", fontsize=11,
                     fontweight="bold", color=TEXT)

        # Peak and total in the corner, so each panel's case scale is explicit.
        peak, total = np.nanmax(d["wnv_cases"]), np.nansum(d["wnv_cases"])
        ax.text(0.01, 0.97, f"Cases axis: own scale · peak {peak:.0f}/week · total {total:,.0f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=8, color=TEXT_MUTED,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8), zorder=5)

        # --- right axis: weather z-scores, same limits in every panel --------
        ax2 = ax.twinx()
        ax2.axhline(0, color=TEXT_MUTED, lw=0.6, ls=(0, (3, 3)), zorder=1)
        for v, style in LINE_STYLE.items():
            ax2.plot(d[DATE], d[f"{v}_z"], **style)
        ax2.set_ylim(*zlim)
        ax2.set_ylabel("Standardized value (z-score)", color=TEXT_MUTED, fontsize=9)
        ax2.tick_params(axis="y", labelsize=8, colors=TEXT_MUTED)

        # Draw cases behind the lines; keep axes recessive.
        ax.set_zorder(ax2.get_zorder() - 1)
        ax.patch.set_visible(False)
        ax2.patch.set_visible(True)
        ax2.patch.set_alpha(0)
        ax.grid(axis="x", color=GRID, lw=0.6)
        for a in (ax, ax2):
            for side in ("top",):
                a.spines[side].set_visible(False)
            for side in ("left", "right", "bottom"):
                a.spines[side].set_color("#b5b3ad")

        ax.set_xlim(xmin, xmax)
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_minor_locator(mdates.YearLocator(1))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.tick_params(axis="x", labelsize=8, colors=TEXT_MUTED)

    # One shared legend for the whole figure.
    handles = [Patch(color=CASE_COLOR, label="Weekly WNV cases (left axis, sum of counties)")]
    for v, style in LINE_STYLE.items():
        handles.append(Line2D([], [], color=style["color"], lw=2,
                              alpha=max(style["alpha"], 0.7),
                              label=f"{WEATHER[v]}, z-score (right axis)"))
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.925), fontsize=9.5)

    fig.suptitle("Weekly West Nile virus cases and same-week weather by California region",
                 x=0.055, y=0.985, ha="left", fontsize=14, fontweight="bold", color=TEXT)
    fig.text(0.055, 0.962, textwrap.fill(subtitle, 190), ha="left", va="top",
             fontsize=9.5, color=TEXT_MUTED, linespacing=1.4)

    fig.savefig(out_png, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved {out_png.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    df = add_region(load_county_weeks())
    agg, _ = aggregate(df)

    agg.to_csv(CSV_OUT, index=False, date_format="%Y-%m-%d")
    print(f"\nSaved {CSV_OUT.relative_to(ROOT)} ({len(agg)} region-weeks)")

    first, last = agg[DATE].min(), agg[DATE].max()
    base = ("Weather z-scored against one statewide baseline (mean and SD over all region-weeks, "
            "every week of the year); right-axis limits shared across panels. "
            "Temperature, precipitation, humidity = unweighted county means. No lags.")
    draw(agg, PNG_ALL,
         f"All weeks, {first:%b %Y} to {last:%b %Y}. {base}")
    lo, hi = SEASON_WEEKS
    draw(season_only(agg), PNG_SEASON,
         f"Transmission season only (MMWR weeks {lo}-{hi}), gaps between seasons. {base}")


if __name__ == "__main__":
    main()
