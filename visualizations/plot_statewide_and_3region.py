"""Statewide and 3-region time series of weekly WNV cases, California.

Reads the county-week table built by src/build_dataset.py and draws two figures:

  1. statewide_timeseries_cases_weather.png
       One panel, all 58 counties. Weekly total cases (gray bars, left axis) with
       average temperature, precipitation and specific humidity (lines, right
       axis), each z-scored over the full statewide series so they share one axis.

  2. regional_timeseries_cases_3region.png
       Cases only, 3 stacked panels (shared time axis, independent case axes) for
       the regions of Snyder et al. 2020, "West Nile virus in California,
       2003-2018: A persistent threat", PLoS NTD:
         Central Valley (18), Southern California (7), Other California (33).

No lags: weather is plotted in the same week as the cases.

Outputs (written next to this script):
  statewide_timeseries_cases_weather.png
  regional_timeseries_cases_3region.png
  statewide_week.csv
  region3_week_cases.csv

Run from anywhere:  python visualizations/plot_statewide_and_3region.py
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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

PNG_STATE = OUT_DIR / "statewide_timeseries_cases_weather.png"
PNG_REGION = OUT_DIR / "regional_timeseries_cases_3region.png"
CSV_STATE = OUT_DIR / "statewide_week.csv"
CSV_REGION = OUT_DIR / "region3_week_cases.csv"

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
# Columns in the county-week table
COUNTY, YEAR, WEEK, DATE, NDAYS = "county", "mmwr_year", "mmwr_week", "week_start", "n_days"
CASES = "wnv_cases"
WEATHER = {  # column -> legend label (units of the raw variable)
    "tavg": "Avg temperature (°C)",
    "prcp_total": "Precipitation (mm/week)",
    "sph": "Specific humidity (kg/kg)",
}

# Snyder et al. 2020 regions. "Other California" is every county not listed here.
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

# Colors. Cases are a neutral gray so they don't compete with the weather lines.
# The three weather colors are the first three slots of a colorblind-safe
# categorical palette (distinguishable under common color-vision deficiencies).
CASE_COLOR = "#9a9893"
LINE_STYLE = {
    "tavg":       dict(color="#eb6834", lw=0.9, alpha=0.95, zorder=3),  # orange
    "prcp_total": dict(color="#2a78d6", lw=0.5, alpha=0.45, zorder=2),  # blue, thin + see-through
    "sph":        dict(color="#1baf7a", lw=0.9, alpha=0.95, zorder=3),  # aqua
}
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"
SPINE = "#b5b3ad"


# ---------------------------------------------------------------------------
# 1. Load and clean
# ---------------------------------------------------------------------------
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
    df = df[df[NDAYS] >= 7].copy()

    n = df[COUNTY].nunique()
    if n != 58:
        raise SystemExit(f"Expected 58 counties in the data, found {n}")
    return df


# ---------------------------------------------------------------------------
# 2. Map counties to the 3 Snyder et al. regions (stop on any mismatch)
# ---------------------------------------------------------------------------
def add_region(df: pd.DataFrame) -> pd.DataFrame:
    counties = set(df[COUNTY])
    listed = CENTRAL_VALLEY + SOUTHERN_CA

    # Every listed county must exist in the data, and appear in only one list.
    unmatched = sorted(set(listed) - counties)
    if unmatched:
        raise SystemExit(f"Region counties not found in the data: {unmatched}")
    if len(listed) != len(set(listed)):
        raise SystemExit("A county is listed in more than one region")

    county_to_region = {c: "Central Valley" for c in CENTRAL_VALLEY}
    county_to_region |= {c: "Southern California" for c in SOUTHERN_CA}
    others = sorted(counties - set(listed))
    county_to_region |= {c: OTHER for c in others}

    # Check the counts: 18 / 7 / 33 = 58.
    counts = pd.Series(county_to_region).value_counts().reindex(REGION_ORDER)
    print("\nRegion county counts:", ", ".join(f"{r} = {n}" for r, n in counts.items()),
          f"(total {counts.sum()})")
    if counts.to_dict() != EXPECTED_COUNTS:
        raise SystemExit(f"Region counts {counts.to_dict()} != expected {EXPECTED_COUNTS}")

    print(f"\nCounties assigned to '{OTHER}' ({len(others)}):")
    print(textwrap.fill(", ".join(others), 90, initial_indent="  ", subsequent_indent="  "))

    df["region"] = df[COUNTY].map(county_to_region)
    return df


# ---------------------------------------------------------------------------
# 3. Aggregate
# ---------------------------------------------------------------------------
def statewide_week(df: pd.DataFrame) -> pd.DataFrame:
    """Statewide week: SUM of cases, unweighted county MEAN of weather, then z-score
    each weather variable over the full statewide series."""
    sw = (
        df.groupby([DATE, YEAR, WEEK], as_index=False)
        .agg(n_counties=(COUNTY, "nunique"),
             wnv_cases=(CASES, "sum"),
             **{v: (v, "mean") for v in WEATHER})
        .sort_values(DATE)
    )
    short = sw[sw["n_counties"] != 58]
    if len(short):
        print(f"WARNING: {len(short)} statewide weeks have fewer than 58 counties")

    print(f"\nz-score baseline (full statewide series, n = {len(sw)} weeks):")
    for v in WEATHER:
        mu, sd = sw[v].mean(), sw[v].std(ddof=1)
        sw[f"{v}_z"] = (sw[v] - mu) / sd
        print(f"  {v:<11} mean = {mu:.6g}   SD = {sd:.6g}   ({WEATHER[v]})")
    return sw


def region_week(df: pd.DataFrame) -> pd.DataFrame:
    """Region week: SUM of cases over each region's counties."""
    rw = (
        df.groupby(["region", DATE, YEAR, WEEK], as_index=False)
        .agg(n_counties=(COUNTY, "nunique"), wnv_cases=(CASES, "sum"))
    )
    rw["region"] = pd.Categorical(rw["region"], REGION_ORDER, ordered=True)
    rw = rw.sort_values(["region", DATE])
    short = rw[rw["n_counties"] != rw["region"].map(EXPECTED_COUNTS).astype(int)]
    if len(short):
        print(f"WARNING: {len(short)} region-weeks are missing counties")
    return rw


# ---------------------------------------------------------------------------
# 4. Plot helpers
# ---------------------------------------------------------------------------
def style_time_axis(ax, xmin, xmax):
    ax.set_xlim(xmin, xmax)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_minor_locator(mdates.YearLocator(1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(axis="x", labelsize=9, colors=TEXT_MUTED)
    ax.grid(axis="x", which="both", color=GRID, lw=0.6)


def style_spines(*axes):
    for a in axes:
        a.spines["top"].set_visible(False)
        for side in ("left", "right", "bottom"):
            a.spines[side].set_color(SPINE)


def case_bars(ax, d, ylabel="Weekly WNV cases"):
    """Weekly case bars on the left axis, with its own scale and label."""
    ax.bar(d[DATE], d["wnv_cases"], width=7, align="edge",
           color=CASE_COLOR, linewidth=0, zorder=1)
    ax.set_ylim(0, max(1, d["wnv_cases"].max()) * 1.08)
    ax.set_ylabel(ylabel, color=TEXT_MUTED, fontsize=10)
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=5, integer=True))
    ax.tick_params(axis="y", labelsize=9, colors=TEXT_MUTED)


def titles(fig, title, subtitle, left):
    fig.suptitle(title, x=left, y=0.985, ha="left", fontsize=14,
                 fontweight="bold", color=TEXT)
    fig.text(left, 0.94, textwrap.fill(subtitle, 170), ha="left", va="top",
             fontsize=9.5, color=TEXT_MUTED, linespacing=1.4)


# ---------------------------------------------------------------------------
# 5. Figure 1: statewide cases + weather
# ---------------------------------------------------------------------------
def plot_statewide(sw: pd.DataFrame) -> None:
    xmin, xmax = sw[DATE].min(), sw[DATE].max() + pd.Timedelta(days=7)
    fig, ax = plt.subplots(figsize=(16, 6.5))
    fig.subplots_adjust(left=0.05, right=0.95, top=0.83, bottom=0.08)

    case_bars(ax, sw, "Weekly WNV cases (all 58 counties)")

    # Right axis: z-scored weather, one shared scale.
    ax2 = ax.twinx()
    ax2.axhline(0, color=TEXT_MUTED, lw=0.6, ls=(0, (3, 3)), zorder=1)
    for v, style in LINE_STYLE.items():
        ax2.plot(sw[DATE], sw[f"{v}_z"], **style)
    ax2.set_ylabel("Standardized value (z-score)", color=TEXT_MUTED, fontsize=10)
    ax2.tick_params(axis="y", labelsize=9, colors=TEXT_MUTED)

    # Cases behind the lines.
    ax.set_zorder(ax2.get_zorder() - 1)
    ax.patch.set_visible(False)
    style_time_axis(ax, xmin, xmax)
    style_spines(ax, ax2)

    # One legend.
    handles = [Patch(color=CASE_COLOR, label="Weekly WNV cases (left axis, sum of counties)")]
    for v, style in LINE_STYLE.items():
        handles.append(Line2D([], [], color=style["color"], lw=2,
                              alpha=max(style["alpha"], 0.7),
                              label=f"{WEATHER[v]}, z-score (right axis)"))
    fig.legend(handles=handles, loc="upper left", ncol=4, frameon=False,
               bbox_to_anchor=(0.045, 0.905), fontsize=9.5)

    titles(fig, "California: weekly West Nile virus cases and same-week weather",
           f"Statewide, {sw[DATE].min():%b %Y} to {sw[DATE].max():%b %Y}. Cases summed over all "
           "58 counties; weather = unweighted mean of the 58 county values, each z-scored over the "
           "full weekly series. No lags.", left=0.05)

    fig.savefig(PNG_STATE, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved {PNG_STATE.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# 6. Figure 2: cases by 3 regions
# ---------------------------------------------------------------------------
def plot_regions(rw: pd.DataFrame) -> None:
    xmin, xmax = rw[DATE].min(), rw[DATE].max() + pd.Timedelta(days=7)
    fig, axes = plt.subplots(3, 1, figsize=(16, 10), sharex=True)
    fig.subplots_adjust(left=0.06, right=0.97, top=0.87, bottom=0.05, hspace=0.32)

    for ax, region in zip(axes, REGION_ORDER):
        d = rw[rw["region"] == region]
        case_bars(ax, d)
        ax.set_title(f"{region} ({EXPECTED_COUNTS[region]} counties)", loc="left",
                     fontsize=11.5, fontweight="bold", color=TEXT)
        # Note the panel's own scale, peak and total.
        ax.text(0.005, 0.96,
                f"Own y-axis scale · peak {d['wnv_cases'].max():.0f} cases/week · "
                f"total {d['wnv_cases'].sum():,.0f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=9, color=TEXT_MUTED,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        style_time_axis(ax, xmin, xmax)
        style_spines(ax)
        ax.spines["right"].set_visible(False)

    titles(fig, "Weekly West Nile virus cases by California region",
           f"{rw[DATE].min():%b %Y} to {rw[DATE].max():%b %Y}. Cases summed over each region's "
           "counties. Regions from Snyder et al. 2020 (PLoS NTD). Y-axes are independent: "
           "compare shapes and timing across panels, not bar heights.", left=0.06)

    fig.savefig(PNG_REGION, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved {PNG_REGION.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    df = add_region(load_county_weeks())

    sw = statewide_week(df)
    rw = region_week(df)
    sw.to_csv(CSV_STATE, index=False, date_format="%Y-%m-%d")
    rw.to_csv(CSV_REGION, index=False, date_format="%Y-%m-%d")
    print(f"\nSaved {CSV_STATE.relative_to(ROOT)} ({len(sw)} weeks)")
    print(f"Saved {CSV_REGION.relative_to(ROOT)} ({len(rw)} region-weeks)")

    plot_statewide(sw)
    plot_regions(rw)


if __name__ == "__main__":
    main()
