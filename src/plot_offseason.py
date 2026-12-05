"""Predictor and WNV case trends over the offseason (November through May), statewide.

Two figures, each with the same six panels: WNV cases, then five predictors (mean
temperature, weekly precipitation, vapor pressure deficit, minimum relative humidity and
drought severity). Each predictor is averaged across the 58 counties for each week
(cases are summed). Only seasons whose offseason is complete are included, 2006-07
through 2025-26 (the CDPH file ends in September 2026, so 2026-27 is still in progress).

1. offseason_by_season.png: one point per season. Dashed lines are linear trends, with
   the slope per decade in each panel title.
2. offseason_weekly_profile.png: one point per week of the season (week 0 is the first week
   starting in November). Lines are medians across seasons, bands are the interquartile
   range, and 2025-26 is drawn over them in ink.

Run from the project root:  python -m src.plot_offseason
Output: outputs/figures/offseason_by_season.png, outputs/figures/offseason_weekly_profile.png
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

from src.config import PROCESSED, ROOT, START_YEAR

DATA = PROCESSED / "ca_wnv_weather_weekly.csv"
OUT_DIR = ROOT / "outputs" / "figures"
OFFSEASON_MONTHS = [11, 12, 1, 2, 3, 4, 5]
LAST_SEASON = 2025  # 2025-26, the latest complete offseason

PREDICTORS = [
    ("tavg", "Mean temperature (°C)"),
    ("prcp_total", "Precipitation (mm per week)"),
    ("vpd", "Vapor pressure deficit (kPa)"),
    ("rmin", "Daily minimum relative humidity (%)"),
    ("usdm_dsci", "Drought severity (USDM DSCI, 0–500)"),
]
# Categorical slots 1 and 2 of the reference palette, as in the other plot scripts.
CASES_COLOR = "#2a78d6"
PREDICTOR_COLOR = "#1baf7a"
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"

# Offset in weeks from November 1, for the month ticks on the weekly profile.
MONTH_STARTS = [("Nov", "2000-11-01"), ("Dec", "2000-12-01"), ("Jan", "2001-01-01"),
                ("Feb", "2001-02-01"), ("Mar", "2001-03-01"), ("Apr", "2001-04-01"),
                ("May", "2001-05-01")]


def load_offseason() -> pd.DataFrame:
    d = pd.read_csv(DATA, parse_dates=["week_start"])
    d = d[d["week_start"].dt.month.isin(OFFSEASON_MONTHS)].copy()
    # A season is named for the year its November falls in: Jan-May 2026 is 2025-26.
    d["season"] = np.where(d["week_start"].dt.month >= 11, d["week_start"].dt.year,
                           d["week_start"].dt.year - 1)
    d = d[(d["season"] >= START_YEAR) & (d["season"] <= LAST_SEASON)]
    nov1 = pd.to_datetime(d["season"].astype(str) + "-11-01")
    d["week_of_season"] = ((d["week_start"] - nov1).dt.days / 7).round().astype(int)
    return d


def statewide_weekly(d: pd.DataFrame) -> pd.DataFrame:
    aggs = {"cases": ("wnv_cases", "sum")} | {v: (v, "mean") for v, _ in PREDICTORS}
    return d.groupby(["season", "week_of_season"], as_index=False).agg(**aggs)


def style_axis(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK_2, labelsize=8.5)


def slope_per_decade(x: np.ndarray, y: np.ndarray) -> float:
    return np.polyfit(x, y, 1)[0] * 10


def panel_title(label: str, slope: float) -> str:
    return f"{label}\n{slope:+.2g} per decade (linear trend)"


def season_label(season: int) -> str:
    return f"{season}–{str(season + 1)[-2:]}"


def plot_by_season(weekly: pd.DataFrame, out) -> None:
    by_season = weekly.groupby("season").agg(
        cases=("cases", "sum"), **{v: (v, "mean") for v, _ in PREDICTORS})
    x = by_season.index.to_numpy()
    panels = [("cases", "WNV cases in the offseason (statewide)")] + PREDICTORS

    fig, axes = plt.subplots(3, 2, figsize=(12, 11), dpi=150, facecolor=SURFACE)
    for ax, (col, label) in zip(axes.flat, panels):
        y = by_season[col].to_numpy(dtype=float)
        slope = slope_per_decade(x, y)
        style_axis(ax)
        if col == "cases":
            ax.bar(x, y, color=CASES_COLOR, width=0.7, linewidth=0)
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        else:
            ax.plot(x, y, color=PREDICTOR_COLOR, linewidth=2.2, marker="o", markersize=4)
        ax.plot(x, np.polyval(np.polyfit(x, y, 1), x), color=INK_2, linewidth=1.2,
                linestyle="--")
        ax.set_title(panel_title(label, slope), loc="left", fontsize=9.5, color=INK)
        ax.set_xticks(x)
        ax.set_xticklabels([season_label(s) for s in x], rotation=45, ha="right",
                           fontsize=7.5)
        ax.set_xlim(x.min() - 0.8, x.max() + 0.8)
        ax.tick_params(labelbottom=True)

    fig.suptitle("Offseason (November–May) trends: WNV cases and predictors, statewide",
                 x=0.01, ha="left", color=INK, fontsize=12, fontweight="bold")
    fig.text(0.01, 0.955,
             f"Seasons {season_label(x.min())} to {season_label(x.max())}. Predictors are "
             "county means of each season's weekly values; cases are season totals. "
             "Dashed line: linear trend.", fontsize=8.5, color=INK_2, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, facecolor=SURFACE)


def plot_weekly_profile(weekly: pd.DataFrame, out) -> None:
    latest = weekly[weekly["season"] == LAST_SEASON].set_index("week_of_season")
    weeks = np.sort(weekly["week_of_season"].unique())
    grouped = weekly.groupby("week_of_season")
    panels = [("cases", "WNV cases per week (mean across seasons)")] + PREDICTORS

    fig, axes = plt.subplots(3, 2, figsize=(12, 11), dpi=150, facecolor=SURFACE)
    for ax, (col, label) in zip(axes.flat, panels):
        style_axis(ax)
        if col == "cases":
            mean = grouped["cases"].sum() / grouped["season"].nunique()
            ax.bar(weeks, mean.reindex(weeks), color=CASES_COLOR, width=0.75, linewidth=0,
                   label="Mean across seasons")
            ax.plot(latest.index, latest["cases"].reindex(weeks), color=INK, marker="o",
                    markersize=4, linewidth=1.6, label=f"{season_label(LAST_SEASON)}")
            ax.legend(frameon=False, fontsize=8, labelcolor=INK_2, loc="upper right")
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.set_title(label, loc="left", fontsize=9.5, color=INK)
        else:
            q1 = grouped[col].quantile(0.25).reindex(weeks)
            med = grouped[col].median().reindex(weeks)
            q3 = grouped[col].quantile(0.75).reindex(weeks)
            ax.fill_between(weeks, q1, q3, color=PREDICTOR_COLOR, alpha=0.2, linewidth=0)
            ax.plot(weeks, med, color=PREDICTOR_COLOR, linewidth=2.2,
                    label="Median across seasons")
            ax.plot(latest.index, latest[col].reindex(weeks), color=INK, marker="o",
                    markersize=4, linewidth=1.6, label=f"{season_label(LAST_SEASON)}")
            ax.legend(frameon=False, fontsize=8, labelcolor=INK_2, loc="best")
            ax.set_title(label, loc="left", fontsize=9.5, color=INK)
        ax.set_xticks([(pd.Timestamp(d) - pd.Timestamp("2000-11-01")).days / 7
                       for _, d in MONTH_STARTS])
        ax.set_xticklabels([m for m, _ in MONTH_STARTS])
        ax.set_xlim(weeks.min() - 0.5, weeks.max() + 0.5)

    fig.suptitle("Offseason weekly profile: predictors and WNV cases by week of the season",
                 x=0.01, ha="left", color=INK, fontsize=12, fontweight="bold")
    fig.text(0.01, 0.955,
             f"Seasons {season_label(weekly['season'].min())} to "
             f"{season_label(weekly['season'].max())}. Bands are the interquartile range "
             f"across seasons; {season_label(LAST_SEASON)} is drawn in ink.",
             fontsize=8.5, color=INK_2, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, facecolor=SURFACE)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    weekly = statewide_weekly(load_offseason())

    out = OUT_DIR / "offseason_by_season.png"
    plot_by_season(weekly, out)
    print(f"Wrote {out.relative_to(ROOT)}")

    out = OUT_DIR / "offseason_weekly_profile.png"
    plot_weekly_profile(weekly, out)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
