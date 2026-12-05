"""Statewide and regional WNV incidence with same-week weather, California.

Reads the county-week table built by src/build_dataset.py and draws two figures:

  1. statewide_stacked_incidence_weather.png
       4 stacked panels sharing one time axis, each in real units:
         weekly WNV incidence per 100,000 (statewide cases / statewide population),
         avg temperature (°C), specific humidity (g/kg), weekly precipitation (mm).
       Weather = unweighted mean of the 58 county values.

  2. regional_incidence_with_map.png
       Left: map of the 58 counties colored by region.
       Right: weekly incidence per 100,000 for each region (region cases / region
       population), 3 stacked panels on the SAME y-axis scale so regions can be
       compared directly. Each region has the same color on the map and in its panel.

Regions are from Snyder et al. 2020, "West Nile virus in California, 2003-2018:
A persistent threat", PLoS NTD: Central Valley (18), Southern California (7),
Other California (33).

Population: annual Census county estimates (column `population`, matched to each
county's MMWR year by src/build_dataset.py from data/raw/ca_county_population.csv).
Years after the latest estimate reuse it (flagged by `pop_carried_forward`).

County boundaries: data/raw/ca_counties.gpkg, the 58 California counties from the
Census 2023 cartographic boundary file (cb_2023_us_county_500k), saved by
src/download_gridmet.py.

No lags: weather is plotted in the same week as the cases.

Outputs (written next to this script):
  statewide_stacked_incidence_weather.png
  regional_incidence_with_map.png
  statewide_week.csv
  region3_week_incidence.csv

Run from anywhere:  python visualizations/plot_statewide_and_regional_incidence.py
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window
import geopandas as gpd
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
from matplotlib.patches import Patch

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
SHAPES = ROOT / "data" / "raw" / "ca_counties.gpkg"

PNG_STATE = OUT_DIR / "statewide_stacked_incidence_weather.png"
PNG_REGION = OUT_DIR / "regional_incidence_with_map.png"
CSV_STATE = OUT_DIR / "statewide_week.csv"
CSV_REGION = OUT_DIR / "region3_week_incidence.csv"

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
# Columns in the county-week table
COUNTY, YEAR, WEEK, DATE, NDAYS = "county", "mmwr_year", "mmwr_week", "week_start", "n_days"
CASES, POP, POP_CF = "wnv_cases", "population", "pop_carried_forward"
WEATHER = ["tavg", "sph", "prcp_total"]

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

# Region colors: the first three slots of a colorblind-safe categorical palette.
# These three stay distinguishable from one another in every pairing (needed on a
# map, where any two regions can touch), including under common color-vision
# deficiencies. The same color marks a region on the map and in its panel.
REGION_COLOR = {
    "Central Valley": "#2a78d6",       # blue
    "Southern California": "#eb6834", # orange
    OTHER: "#1baf7a",                  # aqua
}

# Figure 1 colors: each panel has its own labeled axis, so color carries no
# identity there. Incidence is a neutral gray, weather lines are dark ink. This
# keeps the region colors of figure 2 from being read as variables.
BAR_GRAY = "#8f8d88"
INK = "#3d3c39"

# Figure 1 text and color standard: Arial throughout; bold black descriptive title;
# gray50 subtitle; a gray50 subtitle under each panel title; brief source line.
# One fixed color per variable: incidence black, temperature red, humidity green,
# precipitation purple. (Each panel also has its own title and axis label, so color
# is never the only cue.)
FIG1_TITLE = "#000000"
FIG1_GRAY50 = "#7f7f7f"
FIG1_COLORS = {
    "incidence_per_100k": "#000000",  # black
    "tavg": "#d62728",                # red (heat)
    "sph_gkg": "#1a8a3a",             # green (humidity)
    "prcp_total": "#6a3d9a",          # purple (precipitation)
}
FIG1_SOURCE = ("Source: California Department of Public Health (weekly human WNV cases); "
               "NOAA nClimGrid-Daily (temperature, precipitation); gridMET (specific "
               "humidity); U.S. Census Bureau (county population estimates).")
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"
SPINE = "#b5b3ad"


# ---------------------------------------------------------------------------
# 1. Load and clean
# ---------------------------------------------------------------------------
def load_county_weeks() -> pd.DataFrame:
    cols = [COUNTY, "fips", YEAR, WEEK, DATE, NDAYS, CASES, POP, POP_CF, *WEATHER]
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

    # Population must be present and positive for every county-week.
    bad = df[df[POP].isna() | (df[POP] <= 0)]
    if len(bad):
        raise SystemExit(f"{len(bad)} county-weeks have missing or zero population")
    carried = sorted(int(y) for y in df.loc[df[POP_CF], YEAR].unique())
    if carried:
        print(f"NOTE: population for MMWR year(s) {carried} reuses the latest Census estimate.")

    df["sph_gkg"] = df["sph"] * 1000  # kg/kg -> g/kg, easier to read
    return df


# ---------------------------------------------------------------------------
# 2. Map counties to the 3 Snyder et al. regions (stop on any mismatch)
# ---------------------------------------------------------------------------
def region_lookup(counties: set) -> dict:
    listed = CENTRAL_VALLEY + SOUTHERN_CA
    unmatched = sorted(set(listed) - counties)
    if unmatched:
        raise SystemExit(f"Region counties not found in the data: {unmatched}")
    if len(listed) != len(set(listed)):
        raise SystemExit("A county is listed in more than one region")

    lookup = {c: "Central Valley" for c in CENTRAL_VALLEY}
    lookup |= {c: "Southern California" for c in SOUTHERN_CA}
    others = sorted(counties - set(listed))
    lookup |= {c: OTHER for c in others}

    # Check the counts: 18 / 7 / 33 = 58.
    counts = pd.Series(lookup).value_counts().reindex(REGION_ORDER)
    print("\nRegion county counts:", ", ".join(f"{r} = {n}" for r, n in counts.items()),
          f"(total {counts.sum()})")
    if counts.to_dict() != EXPECTED_COUNTS:
        raise SystemExit(f"Region counts {counts.to_dict()} != expected {EXPECTED_COUNTS}")

    print(f"\nCounties assigned to '{OTHER}' ({len(others)}):")
    print(textwrap.fill(", ".join(others), 90, initial_indent="  ", subsequent_indent="  "))
    return lookup


# ---------------------------------------------------------------------------
# 3. Aggregate
# ---------------------------------------------------------------------------
def statewide_week(df: pd.DataFrame) -> pd.DataFrame:
    """Statewide week: total cases / total population x 100,000; weather is the
    unweighted mean of the 58 county values."""
    sw = (
        df.groupby([DATE, YEAR, WEEK], as_index=False)
        .agg(n_counties=(COUNTY, "nunique"),
             wnv_cases=(CASES, "sum"),
             population=(POP, "sum"),
             pop_carried_forward=(POP_CF, "any"),
             tavg=("tavg", "mean"),
             sph_gkg=("sph_gkg", "mean"),
             prcp_total=("prcp_total", "mean"))
        .sort_values(DATE)
    )
    if (sw["n_counties"] != 58).any():
        print(f"WARNING: {(sw['n_counties'] != 58).sum()} statewide weeks have < 58 counties")
    sw["incidence_per_100k"] = sw["wnv_cases"] / sw["population"] * 1e5
    return sw


def region_week(df: pd.DataFrame) -> pd.DataFrame:
    """Region week: region cases / region population x 100,000."""
    rw = (
        df.groupby(["region", DATE, YEAR, WEEK], as_index=False)
        .agg(n_counties=(COUNTY, "nunique"),
             wnv_cases=(CASES, "sum"),
             population=(POP, "sum"),
             pop_carried_forward=(POP_CF, "any"))
    )
    rw["region"] = pd.Categorical(rw["region"], REGION_ORDER, ordered=True)
    rw = rw.sort_values(["region", DATE])
    short = rw[rw["n_counties"] != rw["region"].map(EXPECTED_COUNTS).astype(int)]
    if len(short):
        print(f"WARNING: {len(short)} region-weeks are missing counties")
    rw["incidence_per_100k"] = rw["wnv_cases"] / rw["population"] * 1e5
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


def style_panel(ax, ylabel):
    ax.set_ylabel(ylabel, color=TEXT_MUTED, fontsize=9.5)
    ax.tick_params(axis="y", labelsize=9, colors=TEXT_MUTED)
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=4))
    ax.grid(axis="both", which="major", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)


def weekly_bars(ax, d, col, color):
    ax.bar(d[DATE], d[col], width=7, align="edge", color=color, linewidth=0)


def titles(fig, title, subtitle, left, width=170):
    fig.suptitle(title, x=left, y=0.985, ha="left", fontsize=14,
                 fontweight="bold", color=TEXT)
    fig.text(left, 0.948, textwrap.fill(subtitle, width), ha="left", va="top",
             fontsize=9.5, color=TEXT_MUTED, linespacing=1.4)


def panel_title(ax, text):
    ax.set_title(text, loc="left", fontsize=11, fontweight="bold", color=TEXT)


# ---------------------------------------------------------------------------
# 5. Figure 1: statewide stacked panels
# ---------------------------------------------------------------------------
def plot_statewide(sw: pd.DataFrame) -> None:
    with plt.rc_context({"font.family": "Arial"}):
        _plot_statewide(sw)


# Figure 1 text sizes (pt).
FIG1_SIZES = dict(title=24, subtitle=16, panel_title=17, panel_sub=13.5, source=11)
FINAL_DIR = ROOT / "final plots"   # figure 1 is also copied here (PNG + PDF)


def _fig1_wrap(text: str, size: float, inches: float, bold: bool = False) -> str:
    """Wrap text to fit `inches` at `size` pt (average Arial glyph ~0.47 em; bold ~0.51)."""
    return textwrap.fill(text, max(20, int(inches / (size * (0.51 if bold else 0.47) / 72))))


def _fig1_panel_heading(ax, title: str, subtitle: str) -> None:
    """Bold black panel title with a gray50 subtitle line under it (one line each;
    the layout in _plot_statewide reserves exactly that much room)."""
    S = FIG1_SIZES
    sub_h = S["panel_sub"] * 1.3
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 6 + sub_h),
                textcoords="offset points", fontsize=S["panel_sub"], color=FIG1_GRAY50,
                ha="left", va="top")
    ax.set_title(title, loc="left", fontsize=S["panel_title"], fontweight="bold",
                 color=FIG1_TITLE, pad=6 + sub_h + 4)


def _plot_statewide(sw: pd.DataFrame) -> None:
    xmin, xmax = sw[DATE].min(), sw[DATE].max() + pd.Timedelta(days=7)
    first, last = f"{sw[DATE].min():%b %Y}", f"{sw[DATE].max():%b %Y}"
    S = FIG1_SIZES
    W, H = 16, 14.5
    left_in, right_in = 1.12, 0.3
    avail = W - left_in - right_in
    fig = plt.figure(figsize=(W, H))

    # Title block (top), computed in inches so bigger text never overlaps the panels.
    y = H - 0.2
    title = _fig1_wrap("Weekly West Nile virus incidence and same-week weather, California, "
                       f"{first}–{last}", S["title"], avail, bold=True)
    fig.text(left_in / W, y / H, title, ha="left", va="top", fontsize=S["title"],
             fontweight="bold", color=FIG1_TITLE, linespacing=1.15)
    y -= title.count("\n") * S["title"] * 1.2 / 72 + S["title"] * 1.2 / 72 + 0.12
    subtitle = _fig1_wrap(
        "Statewide totals by MMWR week. Incidence = all 58 counties' cases ÷ their "
        "combined Census population (annual estimates) × 100,000. Weather = unweighted "
        "mean of the 58 county values, same week as the cases (no lags). Each panel has "
        "its own y-axis.", S["subtitle"], avail)
    fig.text(left_in / W, y / H, subtitle, ha="left", va="top", fontsize=S["subtitle"],
             color=FIG1_GRAY50, linespacing=1.3)
    y -= (subtitle.count("\n") + 1) * S["subtitle"] * 1.3 / 72

    # Source line (bottom) and room for the shared year labels above it.
    source = _fig1_wrap(FIG1_SOURCE, S["source"], avail)
    fig.text(left_in / W, 0.15 / H, source, ha="left", va="bottom", fontsize=S["source"],
             color=FIG1_GRAY50, linespacing=1.3)
    bottom = 0.15 + (source.count("\n") + 1) * S["source"] * 1.3 / 72 + 0.55

    # Four stacked panels, each with its heading above it.
    head = (6 + S["panel_sub"] * 1.3 + 4 + S["panel_title"] * 1.2) / 72
    gap_top, gap_between = 0.35, 0.35
    panel_h = (y - gap_top - bottom - 4 * head - 3 * gap_between) / 4
    axes, top = [], y - gap_top
    for i in range(4):
        top -= head
        ax = fig.add_axes((left_in / W, (top - panel_h) / H, avail / W, panel_h / H),
                          sharex=axes[0] if axes else None)
        axes.append(ax)
        top -= panel_h + gap_between
        if i < 3:
            ax.tick_params(axis="x", labelbottom=False)

    # 1. Incidence (bars)
    ax = axes[0]
    weekly_bars(ax, sw, "incidence_per_100k", FIG1_COLORS["incidence_per_100k"])
    ax.set_ylim(0, sw["incidence_per_100k"].max() * 1.08)
    style_panel(ax, "Cases per 100,000\nper week")
    _fig1_panel_heading(ax, "WNV incidence",
                        "Statewide cases ÷ statewide population × 100,000, each week")

    # 2-4. Weather (lines). Precipitation is thinner so its spikes stay light.
    for ax, col, label, title, sub, lw in [
        (axes[1], "tavg", "°C", "Average temperature",
         "Weekly mean of daily average temperature, mean of 58 counties (°C)", 0.9),
        (axes[2], "sph_gkg", "g/kg", "Specific humidity",
         "Weekly mean specific humidity, mean of 58 counties (g/kg)", 0.9),
        (axes[3], "prcp_total", "mm per week", "Total precipitation",
         "Weekly total precipitation, mean of 58 counties (mm)", 0.6),
    ]:
        ax.plot(sw[DATE], sw[col], color=FIG1_COLORS[col], lw=lw)
        style_panel(ax, label)
        _fig1_panel_heading(ax, title, sub)
    axes[3].set_ylim(bottom=0)

    for ax in axes:
        style_time_axis(ax, xmin, xmax)

    fig.savefig(PNG_STATE, dpi=300, facecolor="white")
    FINAL_DIR.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FINAL_DIR / f"{PNG_STATE.stem}.{ext}", dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved {PNG_STATE.relative_to(ROOT)} (and a PNG + PDF copy in "
          f"{FINAL_DIR.relative_to(ROOT)}/)")


# ---------------------------------------------------------------------------
# 6. Figure 2: region map + regional incidence
# ---------------------------------------------------------------------------
def load_map(lookup: dict, df: pd.DataFrame) -> gpd.GeoDataFrame:
    """County polygons with a region column. Match on FIPS and confirm the
    names agree, so all 58 counties are mapped."""
    shapes = gpd.read_file(SHAPES)
    data_fips = df.groupby(COUNTY)["fips"].first().astype(int)
    shapes["fips_int"] = shapes["fips"].astype(int)
    by_fips = dict(zip(data_fips.values, data_fips.index))
    shapes["data_county"] = shapes["fips_int"].map(by_fips)

    unmatched = shapes[shapes["data_county"].isna()]
    if len(unmatched) or len(shapes) != 58:
        raise SystemExit(f"Map has {len(shapes)} polygons; unmatched FIPS: "
                         f"{unmatched['fips'].tolist()}")
    name_diff = shapes[shapes["data_county"] != shapes["county"]]
    if len(name_diff):
        raise SystemExit(f"FIPS match but names differ:\n{name_diff[['fips', 'county', 'data_county']]}")

    shapes["region"] = shapes["data_county"].map(lookup)
    print(f"\nMap: {len(shapes)} county polygons matched by FIPS (names agree), "
          f"all mapped to a region.")
    return shapes.to_crs(3310)  # California Albers: equal-area, looks right


def plot_regions(rw: pd.DataFrame, shapes: gpd.GeoDataFrame) -> None:
    xmin, xmax = rw[DATE].min(), rw[DATE].max() + pd.Timedelta(days=7)
    fig = plt.figure(figsize=(17, 9.5))
    gs = fig.add_gridspec(3, 2, width_ratios=[1, 2.6], left=0.02, right=0.985,
                          top=0.86, bottom=0.06, wspace=0.10, hspace=0.32)

    # --- Left: region map ---------------------------------------------------
    ax_map = fig.add_subplot(gs[:, 0])
    shapes.plot(ax=ax_map, color=shapes["region"].map(REGION_COLOR),
                edgecolor="white", linewidth=0.5)
    ax_map.set_axis_off()
    ax_map.set_aspect("equal")
    ax_map.set_anchor("N")  # map to the top, leaving room for the legend below
    handles = [Patch(color=REGION_COLOR[r], label=f"{r} ({EXPECTED_COUNTS[r]} counties)")
               for r in REGION_ORDER]
    # Legend in figure coordinates, below the map (the map axes shrink to the
    # map's own shape, so axes-relative placement would overlap the islands).
    fig.legend(handles=handles, loc="upper left", frameon=False, fontsize=10,
               title="Region (Snyder et al. 2020)", title_fontsize=10,
               alignment="left", bbox_to_anchor=(0.03, 0.30))

    # --- Right: 3 incidence panels, same y scale -----------------------------
    ymax = rw["incidence_per_100k"].max() * 1.08
    axes = []
    for i, region in enumerate(REGION_ORDER):
        ax = fig.add_subplot(gs[i, 1], sharex=axes[0] if axes else None)
        axes.append(ax)
        d = rw[rw["region"] == region]
        weekly_bars(ax, d, "incidence_per_100k", REGION_COLOR[region])
        ax.set_ylim(0, ymax)
        style_panel(ax, "Cases per 100,000\nper week")
        panel_title(ax, f"{region} ({EXPECTED_COUNTS[region]} counties)")
        # Peak and long-run average, to make the shared scale concrete.
        years = d[DATE].dt.year.nunique()
        avg_annual = d["wnv_cases"].sum() / years / d["population"].mean() * 1e5
        ax.text(0.005, 0.95,
                f"Peak {d['incidence_per_100k'].max():.2f} per 100k in one week · "
                f"average {avg_annual:.2f} per 100k per year",
                transform=ax.transAxes, ha="left", va="top", fontsize=9, color=TEXT_MUTED,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        style_time_axis(ax, xmin, xmax)
        if i < 2:
            ax.tick_params(axis="x", labelbottom=False)

    titles(fig, "Weekly West Nile virus incidence by California region",
           f"{rw[DATE].min():%b %Y} to {rw[DATE].max():%b %Y}. Incidence = region cases / region "
           "Census population (annual estimates) × 100,000. All three panels share one y-axis "
           "scale. Regions from Snyder et al. 2020 (PLoS NTD); county boundaries from the US "
           "Census 2023 cartographic boundary file.", left=0.02, width=190)

    fig.savefig(PNG_REGION, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved {PNG_REGION.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    df = load_county_weeks()
    lookup = region_lookup(set(df[COUNTY]))
    df["region"] = df[COUNTY].map(lookup)
    shapes = load_map(lookup, df)

    sw = statewide_week(df)
    rw = region_week(df)
    sw.to_csv(CSV_STATE, index=False, date_format="%Y-%m-%d")
    rw.to_csv(CSV_REGION, index=False, date_format="%Y-%m-%d")
    print(f"\nSaved {CSV_STATE.relative_to(ROOT)} ({len(sw)} weeks)")
    print(f"Saved {CSV_REGION.relative_to(ROOT)} ({len(rw)} region-weeks)")

    plot_statewide(sw)
    plot_regions(rw, shapes)


if __name__ == "__main__":
    main()
