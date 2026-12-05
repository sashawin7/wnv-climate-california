"""Binned scatter plots ("binscatters") of WNV incidence vs. same-week weather
-- LINEAR PRECIPITATION AXIS variant.

Copy of plot_binscatter_weather_incidence.py. The Temperature and Specific
humidity panels are unchanged. Only the Precipitation panel differs:
  - x-axis is linear in mm/week (no symlog, no separate 0 tick).
  - The 0 mm weeks stay a single bin, now plotted at x = 0 on the linear axis.
  - Nonzero weeks: equal-count bins as before; points at the bin mean.
  - LOWESS is fit on ALL county-weeks (zeros included) with precipitation on
    the linear scale, same span (0.3), it=0.
  - Two versions of the combined figure:
      A  full x-range                      -> binscatter_combined_linear_precip_full
      B  x-axis cut at the 99th percentile -> binscatter_combined_linear_precip_p99
         of weekly precip; weeks beyond it stay in the LOWESS fit.
  Only the combined figures and bins/smooth CSVs for precipitation are written
  (all with a _linear_precip suffix); the original outputs are not touched.
  Sections below that describe the log-scale treatment are superseded by this
  note.

Run from anywhere:
  python visualizations/binscatter/plot_binscatter_weather_incidence_linear_precip.py

----- original docstring -----

A model-free look at how weekly human WNV incidence in California counties
relates to each of three weather variables. No regional split. Each point is
the average incidence of the county-weeks in one bin of the predictor; a
LOWESS smooth fit to the underlying county-week rows is drawn on top.

Data
----
data/processed/ca_wnv_weather_weekly.csv  (built by src/build_dataset.py)
  One row per California county per MMWR week. Columns used:
    tavg                Weekly mean of daily average temperature (°C)
    sph                 Weekly mean specific humidity (kg/kg; converted to g/kg here)
    prcp_total          Weekly total precipitation (mm)
    incidence_per_100k  wnv_cases / population * 100,000
                        Population = Census July 1 county estimate for the MMWR
                        year (data/raw/ca_county_population.csv, from
                        src/download_population.py). No row used here relies
                        on a carried-forward estimate.

Filters
-------
  - On-season only: MMWR weeks 20-44 (inclusive).
  - All 58 counties.
  - Years 2006-2025. 2026 is excluded because it is held out for modeling.
  - Same-week weather (lag 0). The *_lag columns are not used.
  - Zero-case county-weeks are kept; they are real observations.

Binning (each predictor separately)
-----------------------------------
  - Equal-count (quantile) bins over the predictor's full range. Start from
    100 bins; if that would put fewer than ~150 rows in a bin on average, use
    the largest bin count that gives >= 150 rows per bin.
  - Bin edges are quantiles of the values, so ties can make bins unequal, and
    heavy ties merge bins (precipitation is recorded to 0.01 mm). The min and
    max rows per bin are printed.
  - Precipitation: many weeks have exactly 0 mm. All zero-precipitation rows go
    in a single bin of their own (bin 0); only the nonzero values are
    quantile-binned. The zero bin is drawn like any other bin.

Per bin
-------
  x = mean of the predictor within the bin
  y = mean incidence of all county-weeks in the bin (unweighted: each
      county-week counts once, regardless of county population)
  No confidence intervals (removed).

Smoothing line
--------------
  LOWESS (statsmodels) fit to the county-week rows themselves, not to the bin
  means, with span LOWESS_FRAC (fraction of rows in each local fit).
  Robustness iterations are turned off (it=0): incidence is mostly zeros, and
  robust LOWESS would treat the rare case weeks as outliers and pull the curve
  toward zero. With it=0 the curve estimates the local mean, which is what the
  bin means show.
  Precipitation: the smooth is fit to the nonzero rows on log10(mm), matching
  the log x-axis. Zero-precipitation weeks are a single x value, so they are
  shown only by their bin point, not by the line.

Outputs (written to visualizations/binscatter/)
----------------------------------------------
  binscatter_tavg.png / .pdf
  binscatter_sph.png  / .pdf
  binscatter_prcp.png / .pdf
  binscatter_combined.png / .pdf      1 x 3 panels, independent x-axes
  bins_tavg.csv, bins_sph.csv, bins_prcp.csv         bin summaries
  smooth_tavg.csv, smooth_sph.csv, smooth_prcp.csv   LOWESS curve (x, fitted y),
      trimmed to the span from the first to the last quantile-bin mean

Run from anywhere:  python visualizations/binscatter/plot_binscatter_weather_incidence.py
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from statsmodels.nonparametric.smoothers_lowess import lowess

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
FINAL_DIR = ROOT / "final plots"   # figures are also copied here (PNG + PDF)

SEASON_WEEKS = (20, 44)    # MMWR weeks kept, inclusive
HOLDOUT_YEAR = 2026        # dropped from exploratory plots
N_BINS_START = 100         # preferred number of quantile bins
MIN_ROWS_PER_BIN = 150     # target floor for average rows per bin
LOWESS_FRAC = 0.3          # LOWESS span: share of rows used in each local fit
DPI = 300

# Colors: bin points in blue; the smooth in dark neutral ink so it reads as a
# summary of the same data, not a second series.
C_POINT = "#2a78d6"
C_SMOOTH = "#2b2b29"
C_TITLE = "#000000"        # titles: black
C_SUBTITLE = "#7f7f7f"     # subtitles, panel subtitles, source line: gray50
C_TEXT = "#0b0b0b"         # axis labels
C_TEXT_2 = "#52514e"       # tick labels, axis lines
C_GRID = "#e4e3df"

# Figure text standard: Arial throughout; bold black descriptive title; gray50
# subtitle; a gray50 subtitle under each panel title; brief source line.
SOURCE = ("Source: California Department of Public Health (human WNV cases); "
          "NOAA nClimGrid-Daily (temperature, precipitation); gridMET "
          "(specific humidity); U.S. Census Bureau (population).")
SUBTITLE = ("Each point is the mean incidence per 100,000 of county-weeks in one "
            "equal-count bin; the line is a LOWESS smooth. All 58 counties, "
            "MMWR weeks 20–44, same-week weather.")

INCIDENCE = "incidence_per_100k"
Y_LABEL = "WNV incidence per 100,000\n(mean of county-weeks in bin)"

# Each predictor: source column, unit conversion, labels.
PREDICTORS = {
    "tavg": dict(
        col="tavg", scale=1.0,
        xlabel="Mean weekly temperature (°C)",
        title="Temperature",
        long_title="WNV incidence by same-week mean temperature",
        zero_bin=False,
    ),
    "sph": dict(
        col="sph", scale=1000.0,           # kg/kg -> g/kg
        xlabel="Specific humidity (g/kg)",
        title="Specific humidity",
        long_title="WNV incidence by same-week specific humidity",
        zero_bin=False,
    ),
    "prcp": dict(
        col="prcp_total", scale=1.0,
        xlabel="Weekly total precipitation (mm)",
        title="Precipitation",
        long_title="WNV incidence by same-week total precipitation",
        zero_bin=True,                      # exact zeros get their own bin
    ),
}
TITLE_SUFFIX = ", California counties, 2006–2025"

plt.rcParams.update({
    "font.family": "Arial",
    "font.size": 9,
    "axes.edgecolor": C_TEXT_2,
    "axes.labelcolor": C_TEXT,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "xtick.color": C_TEXT_2,
    "ytick.color": C_TEXT_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,                     # editable text in the PDF
})


# ---------------------------------------------------------------------------
# Load and filter
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    """Read the county-week table and keep on-season, non-holdout rows."""
    cols = ["county", "mmwr_year", "mmwr_week", INCIDENCE] + [
        p["col"] for p in PREDICTORS.values()
    ]
    df = pd.read_csv(DATA, usecols=cols)
    lo, hi = SEASON_WEEKS
    df = df[df["mmwr_week"].between(lo, hi) & (df["mmwr_year"] != HOLDOUT_YEAR)]
    df = df.reset_index(drop=True)

    # Sanity checks: this is what the plots claim to show.
    assert df["county"].nunique() == 58, "expected all 58 counties"
    assert df[INCIDENCE].notna().all(), "missing incidence"
    return df


# ---------------------------------------------------------------------------
# Binning and bin statistics
# ---------------------------------------------------------------------------
def choose_n_bins(n_rows: int) -> int:
    """100 bins, or the largest count that keeps >= MIN_ROWS_PER_BIN on average."""
    return min(N_BINS_START, n_rows // MIN_ROWS_PER_BIN)


def quantile_bins(x: pd.Series, n_bins: int) -> pd.Series:
    """Equal-count bins labeled 1..k. Edges are value quantiles, so ties can
    make bins unequal; duplicate edges (heavy ties) are merged."""
    codes = pd.qcut(x, q=n_bins, labels=False, duplicates="drop")
    return codes + 1


def summarize_bins(x: pd.Series, y: pd.Series, bins: pd.Series) -> pd.DataFrame:
    """One row per bin: x range, mean x, n rows, mean incidence."""
    table = (
        pd.DataFrame({"x": x, "y": y, "bin": bins})
        .groupby("bin")
        .agg(x_min=("x", "min"), x_max=("x", "max"), x_mean=("x", "mean"),
             n_rows=("x", "size"), mean_incidence=("y", "mean"))
        .reset_index()
    )
    table["bin"] = table["bin"].astype(int)
    return table


def bin_predictor(df: pd.DataFrame, spec: dict) -> tuple[pd.DataFrame, int]:
    """Bin one predictor and return (bin summary table, number of quantile bins)."""
    x = df[spec["col"]] * spec["scale"]
    y = df[INCIDENCE]

    if spec["zero_bin"]:
        # Zeros: one bin of their own (bin 0). Nonzero: quantile bins 1..k.
        is_zero = x == 0
        n_bins = choose_n_bins(int((~is_zero).sum()))
        bins = pd.Series(0, index=x.index)
        bins[~is_zero] = quantile_bins(x[~is_zero], n_bins)
    else:
        n_bins = choose_n_bins(len(x))
        bins = quantile_bins(x, n_bins)

    table = summarize_bins(x, y, bins)
    table.insert(1, "is_zero_bin", table["bin"] == 0)
    n_quantile_bins = int((table["bin"] > 0).sum())  # after any merged edges
    return table, n_quantile_bins


# ---------------------------------------------------------------------------
# Smoothing
# ---------------------------------------------------------------------------
def smooth_predictor(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """LOWESS of incidence on the predictor, fit to county-week rows.

    Returns one row per distinct x value: x (in plot units) and fitted y.
    For precipitation, fit on log10(mm) over nonzero rows only.
    """
    x = (df[spec["col"]] * spec["scale"]).to_numpy()
    y = df[INCIDENCE].to_numpy()

    x_fit = x   # linear for every predictor; precip zeros are included

    if spec["zero_bin"]:
        # Precipitation: fit to ALL county-weeks (zeros included) on linear mm.
        # 58% of rows are exactly 0, more than the 30% span, so at x = 0 every
        # point in the local window has the same x: the local-linear fit is
        # 0/0 (statsmodels returns NaN, and with delta it interpolates from a
        # bogus 0). A local fit whose window has a single x value is just the
        # mean of y there, so set x = 0 to the mean of all zero weeks.
        # Elsewhere evaluate at each distinct nonzero x with no delta
        # interpolation, so nothing is carried over from the x = 0 problem.
        grid = np.unique(x[x > 0])
        fitted = lowess(y, x_fit, frac=LOWESS_FRAC, it=0, xvals=grid)
        out = pd.DataFrame({"x": np.r_[0.0, grid],
                            "fitted_incidence": np.r_[y[x == 0].mean(), fitted]})
        assert out["fitted_incidence"].notna().all()
        return out

    # it=0: no robustness reweighting (see module docstring).
    # delta: skip refitting at points closer than 0.5% of the x range and
    # interpolate instead; speeds up 29k rows with no visible change.
    delta = 0.005 * (x_fit.max() - x_fit.min())
    fit = lowess(y, x_fit, frac=LOWESS_FRAC, it=0, delta=delta,
                 return_sorted=True)
    out = pd.DataFrame({"x": fit[:, 0], "fitted_incidence": fit[:, 1]})
    return out.drop_duplicates("x").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def draw_panel(ax: plt.Axes, table: pd.DataFrame, smooth: pd.DataFrame,
               spec: dict, x_max: float | None = None) -> None:
    """Points at bin means (zero bin included as an ordinary point) + smooth."""
    ax.plot(table["x_mean"], table["mean_incidence"], "o", ms=3.2,
            color=C_POINT, markeredgecolor="white", markeredgewidth=0.4,
            zorder=2, label="Bin mean")
    ax.plot(smooth["x"], smooth["fitted_incidence"], "-", lw=1.8,
            color=C_SMOOTH, zorder=3,
            label=f"LOWESS smooth of county-weeks (span {LOWESS_FRAC})")

    xlabel = spec["xlabel"]
    if spec["zero_bin"]:
        # Linear axis in mm/week. The zero bin sits at x = 0. A small left
        # margin keeps the x = 0 point off the y-axis spine.
        hi = x_max if x_max is not None else ax.get_xlim()[1]
        ax.set_xlim(-0.015 * hi, hi)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(Y_LABEL)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=C_GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.2f"))


def bin_note(table: pd.DataFrame, n_bins: int, zero_bin: bool,
             cut: dict | None = None) -> str:
    q = table[table["bin"] > 0]
    lo, hi = q["n_rows"].min(), q["n_rows"].max()
    rng_txt = f"{lo}" if lo == hi else f"{lo}–{hi}"
    if zero_bin:
        n0 = int(table.loc[table["bin"] == 0, "n_rows"].iloc[0])
        note = (f"{n_bins} equal-count bins of nonzero weeks ({rng_txt} "
                f"county-weeks each) + 1 bin of 0 mm weeks (n = {n0:,}) at x = 0")
        if cut is not None:
            bins_txt = ("1 bin mean" if cut["n_bins_out"] == 1
                        else f"{cut['n_bins_out']} bin means")
            note += (f". Axis cut at the 99th percentile ({cut['x']:.0f} mm): "
                     f"{cut['n_out']:,} county-weeks"
                     + (f" and {bins_txt}" if cut["n_bins_out"] else "")
                     + " lie beyond it; those weeks stay in the LOWESS fit")
        return note
    return f"{n_bins} equal-count bins, {rng_txt} county-weeks each"


# Text sizes (pt) for the title block and panel headings.
SIZES_SINGLE = dict(title=17, subtitle=12.5, panel_title=14, panel_sub=11.5,
                    legend=10, source=8.5)
SIZES_COMBINED = dict(title=21, subtitle=14.5, panel_title=16, panel_sub=12.5,
                      legend=11, source=10)


def wrap(text: str, size: float, inches: float, bold: bool = False) -> str:
    """Wrap text to fit `inches` at `size` pt (average Arial glyph ~0.47 em; bold ~0.51)."""
    per_char = size * (0.51 if bold else 0.47) / 72
    return textwrap.fill(text, max(20, int(inches / per_char)))


def n_lines(s: str) -> int:
    return s.count("\n") + 1


def add_header(fig: plt.Figure, title: str, subtitle: str, sz: dict,
               x_in: float = 0.2, top_in: float = 0.15) -> float:
    """Bold black title and gray50 subtitle at top left, wrapped to the figure width.
    Returns the height (inches from the bottom) where the block ends."""
    W, H = fig.get_size_inches()
    avail = W - 2 * x_in
    y = H - top_in
    t = wrap(title, sz["title"], avail, bold=True)
    fig.text(x_in / W, y / H, t, fontsize=sz["title"], fontweight="bold",
             color=C_TITLE, ha="left", va="top", linespacing=1.15)
    y -= n_lines(t) * sz["title"] * 1.2 / 72 + 0.10
    s = wrap(subtitle, sz["subtitle"], avail)
    fig.text(x_in / W, y / H, s, fontsize=sz["subtitle"], color=C_SUBTITLE,
             ha="left", va="top", linespacing=1.3)
    return y - n_lines(s) * sz["subtitle"] * 1.3 / 72


def panel_heading(subtitle: str, sz: dict, inches: float) -> tuple[str, float]:
    """Wrapped panel subtitle and the heading's total height in inches."""
    s = wrap(subtitle, sz["panel_sub"], inches)
    height_pt = 5 + n_lines(s) * sz["panel_sub"] * 1.3 + 4 + sz["panel_title"] * 1.2
    return s, height_pt / 72


def add_panel_heading(ax: plt.Axes, title: str, wrapped_sub: str, sz: dict,
                      lines: int | None = None) -> None:
    """Bold black panel title with a gray50 subtitle beneath it. `lines` reserves
    room for that many subtitle lines, so titles line up across panels whose
    subtitles wrap differently."""
    sub_h = (lines or n_lines(wrapped_sub)) * sz["panel_sub"] * 1.3
    ax.annotate(wrapped_sub, xy=(0, 1), xycoords="axes fraction",
                xytext=(0, 5 + sub_h), textcoords="offset points",
                fontsize=sz["panel_sub"], color=C_SUBTITLE, ha="left", va="top",
                linespacing=1.3)
    ax.set_title(title, loc="left", pad=5 + sub_h + 4, color=C_TITLE,
                 fontweight="bold", fontsize=sz["panel_title"])


def add_footer(fig: plt.Figure, ax_handles: plt.Axes, sz: dict,
               x_in: float = 0.2) -> float:
    """Source line at the bottom and the legend just above it. Returns the height
    (inches from the bottom) available for the x-axis label and ticks."""
    W, H = fig.get_size_inches()
    src = wrap(SOURCE, sz["source"], W - 2 * x_in)
    fig.text(x_in / W, 0.12 / H, src, fontsize=sz["source"], color=C_SUBTITLE,
             ha="left", va="bottom", linespacing=1.3)
    y = 0.12 + n_lines(src) * sz["source"] * 1.3 / 72 + 0.12
    fig.legend(*ax_handles.get_legend_handles_labels(), loc="lower center", ncol=2,
               frameon=False, fontsize=sz["legend"], bbox_to_anchor=(0.5, y / H),
               borderaxespad=0)
    return y + sz["legend"] * 1.6 / 72


def save(fig: plt.Figure, stem: str) -> None:
    """PNG + PDF next to this script and in the repo's 'final plots' folder."""
    FINAL_DIR.mkdir(exist_ok=True)
    for folder in (OUT_DIR, FINAL_DIR):
        for ext in ("png", "pdf"):
            fig.savefig(folder / f"{stem}.{ext}", dpi=DPI, bbox_inches="tight",
                        pad_inches=0.1)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    df = load_data()
    print(f"Data: {DATA.relative_to(ROOT)}")
    print(f"Rows after filtering: {len(df):,} "
          f"({df['county'].nunique()} counties, "
          f"{df['mmwr_year'].min()}-{df['mmwr_year'].max()})")

    results = {}
    for key, spec in PREDICTORS.items():
        table, n_bins = bin_predictor(df, spec)
        smooth = smooth_predictor(df, spec)
        # Draw the smooth only across the span of the bin means. Beyond the
        # first and last bin it rests on a handful of extreme weeks and the
        # local-linear fit runs off, which is an artifact. For precipitation the
        # zero bin (x = 0) is now on the same linear axis, so the span starts
        # at 0; for temperature/humidity this is identical to the original.
        q = table if spec["zero_bin"] else table[table["bin"] > 0]
        smooth = smooth[smooth["x"].between(q["x_mean"].min(), q["x_mean"].max())]
        if spec["zero_bin"]:
            # Only the precipitation outputs change; write them under new names.
            table.to_csv(OUT_DIR / f"bins_{key}_linear_precip.csv", index=False,
                         float_format="%.6g")
            smooth.to_csv(OUT_DIR / f"smooth_{key}_linear_precip.csv",
                          index=False, float_format="%.6g")
        results[key] = (table, smooth, n_bins)

        q = table[table["bin"] > 0]
        line = (f"  {key:5s} quantile bins = {n_bins:3d}; rows/bin "
                f"min {q['n_rows'].min()}, max {q['n_rows'].max()}, "
                f"median {int(q['n_rows'].median())}")
        if spec["zero_bin"]:
            line += f"; zero bin = {int(table.loc[table['bin'] == 0, 'n_rows'].iloc[0]):,} rows"
        print(line)

    # Precipitation x-range for the two versions.
    prcp = df[PREDICTORS["prcp"]["col"]] * PREDICTORS["prcp"]["scale"]
    p99 = float(prcp.quantile(0.99))
    prcp_table = results["prcp"][0]
    cut = dict(x=p99, n_out=int((prcp > p99).sum()),
               n_bins_out=int((prcp_table["x_mean"] > p99).sum()))
    print(f"  prcp max = {prcp.max():.1f} mm; 99th pct = {p99:.1f} mm; "
          f"{cut['n_out']} county-weeks and {cut['n_bins_out']} bin mean(s) above it")
    versions = {
        "full": dict(x_max=float(prcp.max()) * 1.02, cut=None),
        "p99": dict(x_max=p99, cut=cut),
    }
    for tag, v in versions.items():
        draw_combined(results, v["x_max"], v["cut"],
                      f"binscatter_combined_linear_precip_{tag}")
    print(f"Wrote figures and precipitation CSVs to {OUT_DIR.relative_to(ROOT)}")


def draw_combined(results: dict, prcp_x_max: float, cut: dict | None,
                  stem: str) -> None:
    """Combined 1 x 3 figure: independent x-axes, one shared y-scale so the
    panels' incidence levels can be compared directly."""
    W, H = 14.5, 7.0
    left_in, right_in, xaxis_in, gap_in, wspace = 1.0, 0.2, 0.62, 0.25, 0.10
    fig, axes = plt.subplots(1, 3, figsize=(W, H), sharey=True)
    panel_w = (W - left_in - right_in) / (3 + 2 * wspace)
    header_end = add_header(
        fig, "WNV incidence by same-week temperature, humidity and precipitation"
        + TITLE_SUFFIX, SUBTITLE, SIZES_COMBINED)
    subs = []
    for ax, (key, spec) in zip(axes, PREDICTORS.items()):
        table, smooth, n_bins = results[key]
        is_p = spec["zero_bin"]
        draw_panel(ax, table, smooth, spec, x_max=prcp_x_max if is_p else None)
        subs.append(panel_heading(
            bin_note(table, n_bins, is_p, cut=cut if is_p else None),
            SIZES_COMBINED, panel_w))
    head_h = max(h for _, h in subs)
    bottom = add_footer(fig, axes[0], SIZES_COMBINED) + xaxis_in
    top = header_end - gap_in - head_h
    fig.subplots_adjust(left=left_in / W, right=1 - right_in / W, top=top / H,
                        bottom=bottom / H, wspace=wspace)
    max_lines = max(n_lines(s) for s, _ in subs)
    for ax, (key, spec), (sub, _) in zip(axes, PREDICTORS.items(), subs):
        add_panel_heading(ax, spec["title"], sub, SIZES_COMBINED, lines=max_lines)
    for ax in axes[1:]:
        ax.set_ylabel("")
    save(fig, stem)


if __name__ == "__main__":
    main()
