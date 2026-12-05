"""Lag correlation between weekly WNV cases and earlier weather, to pick one lag per variable
for the project's visualizations. (Modeling does not use these lags; model_prediction/ has its
own pre-specified setup.)

For each weather variable and each lag k = 0..12 weeks, this correlates WNV cases reported in
week t with the same county's weather in week t-k.

- Weather is shifted by matching on (county, week_start - 7k days), so a lag never crosses
  into another county or across a missing week.
- 2026 is left out entirely (as case weeks and in the seasonal averages), because it is the
  held-out modeling year.
- Pooled correlation over all county-weeks, with a 95% interval from resampling whole years
  (weeks within a year are not independent, so resampling years is more honest than
  resampling rows).
- Per-county correlations for counties with at least MIN_CASE_WEEKS weeks with a case. The
  median and IQR across those counties show whether the pooled result holds county by county.

Versions (column `version` in the CSV):

  raw                 Spearman on the values as they are.
  anomaly             Seasonal anomaly, rank-based: each variable is ranked within its
                      county x week-of-year group (about 20 values, one per year) and centered,
                      so it says "how unusual is this week for this county at this time of
                      year". The correlation of those centered ranks is the seasonally adjusted
                      Spearman. THIS IS THE VERSION USED TO CHOOSE LAGS.
  anomaly_minus_mean  Spearman on (value - county x week-of-year mean). Kept for comparison
                      only: with zero-heavy data (cases, and dry-season rain) the ranks of
                      these differences still follow the calendar. A zero-case week scores
                      below average in summer but exactly average in winter, so this version
                      partly brings the seasonal cycle back in.
  anomaly_no_wk52_53  The anomaly version without case weeks 52-53, where CDPH's year-end
                      catch-up reporting puts summer cases into December.

Choosing the lag (from the anomaly version):
  1. If the peak |rho| is at least MIN_MEANINGFUL_RHO and its interval excludes 0, take the
     peak. If the peak lies outside the variable's plausible window but a statistically tied
     lag (the interval of |rho_peak| - |rho_k| includes 0) lies inside it, take the strongest
     tied lag inside the window instead.
  2. If no lag is meaningful, the data cannot choose. Use the biologically expected lag below,
     and flag the variable.

Run from the project root:  python lag_analysis/lag_correlation.py
Redraw only the figure from the saved outputs (no recomputation):
                            python lag_analysis/lag_correlation.py --plot-only
Input:  data/processed/ca_wnv_weather_weekly.csv
Outputs: lag_analysis/outputs/chosen_lags.json            chosen lag per variable (read this)
         lag_analysis/outputs/lag_correlations.csv        every version x variable x lag
         lag_analysis/outputs/per_county_correlations.csv
         lag_analysis/outputs/lag_correlation.png         the figure
"""

import json
import sys
import textwrap
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
OUT_DIR = Path(__file__).resolve().parent / "outputs"

# Biological expectation. CDPH dates cases by the week REPORTED, about 5 weeks after symptom
# onset (Parker 2024, PLOS NTD; docs/OPEN_QUESTIONS.md A5). Published weather-to-onset lags are
# about 2-4 weeks (temperature: 2 weeks in Moirano et al. 2024, Europe; about 27 days in Davis
# et al. 2017, South Dakota; precipitation: 3 weeks in Moirano et al.). Adding the reporting
# delay gives about 7-9 weeks before the report week. See
# model_prediction/outputs/stage1/LITERATURE_REVIEW.md for the papers.
REPORT_DELAY_WEEKS = 5

# column -> label, unit, expected lag, plausible window (weeks), reasoning
VARIABLES = {
    "tavg": dict(
        label="Average temperature", unit="°C", expected=8, window=(6, 10),
        biology="Warmth speeds virus replication in mosquitoes and bird-mosquito "
                "amplification. Published temperature effects peak about 2-4 weeks before "
                "symptom onset; plus about 5 weeks from onset to CDPH report -> about 8 weeks.",
    ),
    "sph": dict(
        label="Humidity (specific)", unit="g/kg", expected=8, window=(6, 10),
        biology="Acts through mosquito survival and activity, on the same "
                "transmission-plus-reporting timeline as temperature -> about 8 weeks.",
    ),
    "prcp_total": dict(
        label="Total precipitation", unit="mm/week", expected=8, window=(6, 10),
        biology="Acts through larval habitat (standing water, about 1-2 weeks from egg to "
                "adult). Published precipitation effect about 3 weeks before onset; plus about "
                "5 weeks to report -> about 8 weeks.",
    ),
}
CASES = "wnv_cases"
LAGS = range(0, 13)
HOLDOUT_YEAR = 2026        # held-out modeling year: not used for anything here
MIN_CASE_WEEKS = 20        # per-county correlations only for counties with >= this many case weeks
MIN_MEANINGFUL_RHO = 0.05  # peak |rho| below this -> no meaningful relationship
N_BOOT = 2000              # year-resampling replicates
SEED = 20261113
CHOICE_VERSION = "anomaly"

# Palette slots 1 and 2 and neutrals, as in src/plot_*.py.
ANOM_COLOR, RAW_COLOR = "#2a78d6", "#eb6834"
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


# ---------------------------------------------------------------- data
def load() -> pd.DataFrame:
    d = pd.read_csv(DATA, parse_dates=["week_start"])
    d = d.sort_values(["county", "week_start"]).reset_index(drop=True)
    assert not d.duplicated(["county", "week_start"]).any(), "duplicate county-weeks"
    # A partial week (fewer than 7 days of weather) isn't comparable to a full one.
    d.loc[d["n_days"] < 7, list(VARIABLES)] = np.nan
    d["sph"] = d["sph"] * 1000  # kg/kg -> g/kg
    # Week 53 exists only in some years; fold it into week 52 for the seasonal groups.
    d["woy"] = d["mmwr_week"].clip(upper=52)
    # Mean-subtracted anomalies (anomaly_minus_mean version), seasonal means from 2006-2025.
    train = d["mmwr_year"] < HOLDOUT_YEAR
    for col in [*VARIABLES, CASES]:
        clim = d[train].groupby(["county", "woy"])[col].mean().rename("clim")
        d[f"{col}_anom"] = d[col] - d[["county", "woy"]].join(clim, on=["county", "woy"])["clim"]
    return d


def paired(d: pd.DataFrame, var: str, k: int) -> pd.DataFrame:
    """Case weeks (2006-2025) joined to the same county's weather k weeks earlier.

    Joining on (county, week_start - 7k days) means a missing week leaves the lag blank
    rather than borrowing from a different week or county. Rows without weather are dropped."""
    out = d.loc[d["mmwr_year"] < HOLDOUT_YEAR,
                ["county", "mmwr_year", "mmwr_week", "woy", "week_start", CASES,
                 f"{CASES}_anom"]]
    w = d[["county", "week_start", var, f"{var}_anom"]].copy()
    w["week_start"] = w["week_start"] + pd.Timedelta(weeks=k)
    w = w.rename(columns={var: "x_raw", f"{var}_anom": "x_anom"})
    p = out.merge(w, on=["county", "week_start"], how="left", validate="one_to_one")
    return p.dropna(subset=["x_raw"]).reset_index(drop=True)


def check_against_pipeline_lags(d: pd.DataFrame) -> None:
    """The pipeline already built lags 1-8 for these variables; ours must match them."""
    train = d[d["mmwr_year"] < HOLDOUT_YEAR].reset_index(drop=True)
    for var in VARIABLES:
        scale = 1000 if var == "sph" else 1
        for k in [1, 2, 3, 4, 6, 8]:
            p = paired(d, var, k).merge(train[["county", "week_start", f"{var}_lag{k}"]],
                                        on=["county", "week_start"])
            ok = np.isclose(p["x_raw"], p[f"{var}_lag{k}"] * scale, rtol=1e-6, atol=1e-9)
            assert ok.all(), f"{var} lag {k}: {(~ok).sum()} rows differ from {var}_lag{k}"


# ---------------------------------------------------------------- statistics
def centered_rank_within(q: pd.DataFrame, col: str) -> np.ndarray:
    g = q.groupby(["county", "woy"])[col]
    return (g.rank() - (g.transform("count") + 1) / 2).to_numpy()


def inputs(q: pd.DataFrame, version: str) -> tuple[np.ndarray, np.ndarray]:
    """Transformed (x, y) whose Pearson correlation is the version's correlation."""
    if version == "raw":
        return q["x_raw"].rank().to_numpy(), q[CASES].rank().to_numpy()
    if version == "anomaly_minus_mean":
        return q["x_anom"].rank().to_numpy(), q[f"{CASES}_anom"].rank().to_numpy()
    if version in ("anomaly", "anomaly_no_wk52_53"):
        return centered_rank_within(q, "x_raw"), centered_rank_within(q, CASES)
    raise ValueError(version)


def pearson(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def boot_corr(x, y, years, all_years, weights) -> np.ndarray:
    """Pooled correlation in each year-resampling replicate.

    The transformed values are held fixed and whole years are reweighted (a standard
    approximation that keeps 2,000 replicates fast)."""
    f = pd.DataFrame({"yr": years, "n": 1.0, "x": x, "y": y,
                      "xx": x * x, "yy": y * y, "xy": x * y})
    s = f.groupby("yr").sum().reindex(all_years, fill_value=0.0)
    t = weights @ s[["n", "x", "y", "xx", "yy", "xy"]].to_numpy()
    n, sx, sy, sxx, syy, sxy = t.T
    return (sxy - sx * sy / n) / np.sqrt((sxx - sx ** 2 / n) * (syy - sy ** 2 / n))


def analyse(d, all_years, weights, eligible):
    rows, county_rows, boot = [], [], {}
    versions = ["raw", "anomaly", "anomaly_minus_mean", "anomaly_no_wk52_53"]
    for var in VARIABLES:
        for k in LAGS:
            p_all = paired(d, var, k)
            for version in versions:
                q = p_all[p_all["mmwr_week"] < 52] if version == "anomaly_no_wk52_53" else p_all
                x, y = inputs(q, version)
                rho = pearson(x, y)
                reps = boot_corr(x, y, q["mmwr_year"].to_numpy(), all_years, weights)
                boot[(version, var, k)] = reps

                per = {}
                for c in eligible:
                    qc = q[q["county"] == c]
                    per[c] = pearson(*inputs(qc, version))
                    county_rows.append({"version": version, "variable": var, "lag_weeks": k,
                                        "county": c, "correlation": per[c]})
                v = np.array([r for r in per.values() if np.isfinite(r)])
                rows.append({
                    "version": version, "variable": var, "lag_weeks": k,
                    "pooled_corr": rho,
                    "pooled_ci_low": np.percentile(reps, 2.5),
                    "pooled_ci_high": np.percentile(reps, 97.5),
                    "n_county_weeks": len(q),
                    "n_counties": len(v),
                    "county_median": np.median(v),
                    "county_q25": np.percentile(v, 25),
                    "county_q75": np.percentile(v, 75),
                    "county_share_same_sign": np.mean(np.sign(v) == np.sign(rho)),
                })
    return pd.DataFrame(rows), pd.DataFrame(county_rows), boot


def summarize(table, boot, version, var) -> dict:
    """Peak, tied lags and whether anything is meaningful, for one version x variable."""
    t = table[(table["version"] == version) & (table["variable"] == var)].set_index("lag_weeks")
    absr = t["pooled_corr"].abs()
    peak = int(absr.idxmax())
    tied = [k for k in LAGS
            if np.percentile(np.abs(boot[(version, var, peak)])
                             - np.abs(boot[(version, var, k)]), 2.5) <= 0]
    r = t.loc[peak]
    meaningful = bool(absr[peak] >= MIN_MEANINGFUL_RHO
                      and np.sign(r["pooled_ci_low"]) == np.sign(r["pooled_ci_high"]))
    return dict(t=t, absr=absr, peak=peak, tied=tied, meaningful=meaningful)


def choose(table, boot, version=CHOICE_VERSION) -> dict:
    chosen = {}
    for var, spec in VARIABLES.items():
        s = summarize(table, boot, version, var)
        lo, hi = spec["window"]
        if s["meaningful"]:
            lag, basis = s["peak"], "strongest correlation"
            reason = f"Strongest seasonally adjusted correlation at lag {lag}."
            in_window = [k for k in s["tied"] if lo <= k <= hi]
            if not lo <= lag <= hi and in_window:
                lag = max(in_window, key=lambda k: s["absr"][k])
                basis = "tied lag in plausible window"
                reason = (f"Peak at lag {s['peak']} is outside the plausible {lo}-{hi} week "
                          f"window; lag {lag} is statistically tied with it and inside it.")
        else:
            lag, basis = spec["expected"], "biological default (no meaningful correlation)"
            reason = (f"No lag from 0 to 12 weeks shows a meaningful seasonally adjusted "
                      f"correlation (peak |rho| = {s['absr'][s['peak']]:.3f} at lag "
                      f"{s['peak']}; all lags statistically tied), so the data cannot choose. "
                      f"Using the biologically expected lag of {lag} weeks.")
        r = s["t"].loc[lag]
        chosen[var] = {
            "lag_weeks": int(lag),
            "basis": basis,
            "meaningful_relationship": s["meaningful"],
            "label": spec["label"],
            "unit": spec["unit"],
            "anomaly_corr_at_lag": round(float(r["pooled_corr"]), 3),
            "anomaly_ci95_at_lag": [round(float(r["pooled_ci_low"]), 3),
                                    round(float(r["pooled_ci_high"]), 3)],
            "anomaly_peak_lag": s["peak"],
            "anomaly_peak_abs_corr": round(float(s["absr"][s["peak"]]), 3),
            "anomaly_tied_lags": s["tied"],
            "plausible_window_weeks": [lo, hi],
            "reason": reason,
            "biology": spec["biology"],
        }
    return chosen


# ---------------------------------------------------------------- figure
# Figure text standard: Arial throughout; bold black descriptive title; gray50 subtitle;
# a gray50 subtitle under each panel title; a short plain-language description and a brief
# source line at the bottom.
TITLE_COLOR, SUBTITLE_COLOR = "#000000", "#7f7f7f"  # black, gray50
SOURCE = ("Source: California Department of Public Health (weekly human WNV cases); "
          "NOAA nClimGrid-Daily (temperature, precipitation); gridMET (specific humidity).")


def plot(table: pd.DataFrame, chosen: dict, n_counties: int, out: Path) -> None:
    with plt.rc_context({"font.family": "Arial"}):
        _plot(table, chosen, n_counties, out)


# Text sizes (pt).
SIZES = dict(title=21, subtitle=14.5, panel_title=17, panel_sub=13, description=12.5,
             source=10)
FINAL_DIR = ROOT / "final plots"   # the figure is also copied here (PNG + PDF)


def _wrap(text: str, size: float, inches: float, bold: bool = False) -> str:
    """Wrap text to fit `inches` at `size` pt (average Arial glyph ~0.47 em; bold ~0.51)."""
    return textwrap.fill(text, max(20, int(inches / (size * (0.51 if bold else 0.47) / 72))))


def _lines(s: str) -> int:
    return s.count("\n") + 1


def _plot(table: pd.DataFrame, chosen: dict, n_counties: int, out: Path) -> None:
    # Layout is computed in inches from the text sizes, so bigger text pushes the panels
    # instead of overlapping them.
    W, H = 14.5, 8.8
    x_in, left_in, right_in, wspace = 0.2, 0.9, 0.2, 0.12
    panel_w = (W - left_in - right_in) / (3 + 2 * wspace)
    fig, axes = plt.subplots(1, 3, figsize=(W, H), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, (var, spec) in zip(axes, VARIABLES.items()):
        ax.set_facecolor(SURFACE)
        ax.axhline(0, color=INK_2, linewidth=0.8)
        for version, color, name in [("raw", RAW_COLOR, "Raw values"),
                                     ("anomaly", ANOM_COLOR, "Seasonal anomaly (used)")]:
            t = table[(table["version"] == version) & (table["variable"] == var)]
            ax.fill_between(t["lag_weeks"], t["county_q25"], t["county_q75"],
                            color=color, alpha=0.18, linewidth=0)
            ax.plot(t["lag_weeks"], t["pooled_corr"], color=color, linewidth=2.2,
                    marker="o", markersize=4.5, label=name, zorder=3)
        c = chosen[var]
        ax.axvline(c["lag_weeks"], color=INK, linewidth=1.1, linestyle=(0, (4, 3)), zorder=2)
        ax.plot(c["lag_weeks"], c["anomaly_corr_at_lag"], "o", markersize=10,
                markerfacecolor=ANOM_COLOR, markeredgecolor=SURFACE, markeredgewidth=2,
                zorder=5)
        note = _wrap(f"Dashed line: {c['lag_weeks']}-week lag"
                     + ("" if c["meaningful_relationship"] else " (biological default)"),
                     SIZES["panel_sub"], panel_w)
        sub_h = _lines(note) * SIZES["panel_sub"] * 1.3   # points
        ax.annotate(note, xy=(0, 1), xycoords="axes fraction", xytext=(0, 6 + sub_h),
                    textcoords="offset points", fontsize=SIZES["panel_sub"],
                    color=SUBTITLE_COLOR, ha="left", va="top", linespacing=1.3)
        ax.set_title(spec["label"], loc="left", fontsize=SIZES["panel_title"],
                     color=TITLE_COLOR, fontweight="bold", pad=6 + sub_h + 4)
        head_in = (6 + sub_h + 4 + SIZES["panel_title"] * 1.2) / 72
        ax.set_xlabel("Lag (weeks before the case report week)", fontsize=11, color=INK_2)
        ax.set_xticks(list(LAGS)[::2])
        ax.set_xticks(list(LAGS), minor=True)
        ax.set_xlim(-0.4, max(LAGS) + 0.4)
        ax.grid(True, axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        for side in ["left", "bottom"]:
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=INK_2, labelsize=10)
    axes[0].set_ylabel("Spearman correlation with WNV cases", fontsize=11, color=INK_2)
    axes[0].set_ylim(-0.25, 0.4)
    # Upper right of the precipitation panel is empty (its raw curve is negative).
    axes[2].legend(frameon=False, fontsize=10.5, loc="upper left", labelcolor=INK)

    # Title block (top).
    avail = W - 2 * x_in
    y = H - 0.15
    title = _wrap("Correlation between weekly WNV cases and weather 0–12 weeks earlier, "
                  "California counties, 2006–2025", SIZES["title"], avail, bold=True)
    fig.text(x_in / W, y / H, title, fontsize=SIZES["title"], fontweight="bold",
             color=TITLE_COLOR, ha="left", va="top", linespacing=1.15)
    y -= _lines(title) * SIZES["title"] * 1.2 / 72 + 0.10
    subtitle = _wrap(
        "Spearman correlation of each county's weekly case count with its own weather "
        "k weeks before the report week. Lines pool all county-weeks; bands show the "
        f"middle 50% of per-county correlations ({n_counties} counties with "
        f"≥{MIN_CASE_WEEKS} case weeks). Seasonal anomaly = how unusual the week's "
        "weather and cases are for that county and time of year.",
        SIZES["subtitle"], avail)
    fig.text(x_in / W, y / H, subtitle, fontsize=SIZES["subtitle"], color=SUBTITLE_COLOR,
             ha="left", va="top", linespacing=1.3)
    y -= _lines(subtitle) * SIZES["subtitle"] * 1.3 / 72
    top_in = y - 0.3 - head_in

    # Short description and source (bottom). The last clause depends on the lag rule's
    # outcome, so it stays true if a rebuild ever finds a real relationship.
    if any(c["meaningful_relationship"] for c in chosen.values()):
        ending = "For at least one variable a lag stands out after seasonal adjustment."
    else:
        ending = ("so the marked 8-week lag is a literature-based default, not one picked "
                  "by the data." if len({c["lag_weeks"] for c in chosen.values()}) == 1
                  else "so the marked lags are literature-based defaults, not picked by "
                       "the data.")
        ending = ("After removing each county's usual seasonal pattern, the correlation "
                  "is near zero at every lag, " + ending)
    description = ("Raw weather and case counts move together mainly because both follow "
                   "the seasons: weather peaks in summer and reported cases follow about "
                   "two months later. " + ending)
    source = _wrap(SOURCE, SIZES["source"], avail)
    fig.text(x_in / W, 0.12 / H, source, fontsize=SIZES["source"], color=SUBTITLE_COLOR,
             ha="left", va="bottom", linespacing=1.3)
    y = 0.12 + _lines(source) * SIZES["source"] * 1.3 / 72 + 0.14
    description = _wrap(description, SIZES["description"], avail)
    fig.text(x_in / W, y / H, description, fontsize=SIZES["description"], color=INK,
             ha="left", va="bottom", linespacing=1.35)
    bottom_in = y + _lines(description) * SIZES["description"] * 1.35 / 72 + 0.75

    fig.subplots_adjust(left=left_in / W, right=1 - right_in / W, top=top_in / H,
                        bottom=bottom_in / H, wspace=wspace)
    fig.savefig(out, dpi=300, facecolor=SURFACE)
    FINAL_DIR.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FINAL_DIR / f"{out.stem}.{ext}", dpi=300, facecolor=SURFACE)
    plt.close(fig)


def plot_from_saved_outputs() -> None:
    """Redraw the figure from the saved CSV and JSON, without rerunning the analysis."""
    table = pd.read_csv(OUT_DIR / "lag_correlations.csv")
    config = json.loads((OUT_DIR / "chosen_lags.json").read_text(encoding="utf-8"))
    plot(table, config["details"], len(config["counties_in_per_county_summary"]),
         OUT_DIR / "lag_correlation.png")
    print(f"Wrote {OUT_DIR.relative_to(ROOT).as_posix()}/lag_correlation.png "
          "(from saved outputs)")


# ---------------------------------------------------------------- main
def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    d = load()
    check_against_pipeline_lags(d)

    train = d[d["mmwr_year"] < HOLDOUT_YEAR]
    case_weeks = train.groupby("county")[CASES].apply(lambda s: int((s > 0).sum()))
    eligible = sorted(case_weeks[case_weeks >= MIN_CASE_WEEKS].index)

    all_years = np.arange(train["mmwr_year"].min(), HOLDOUT_YEAR)
    rng = np.random.default_rng(SEED)
    weights = rng.multinomial(len(all_years), np.full(len(all_years), 1 / len(all_years)),
                              size=N_BOOT).astype(float)

    table, per_county, boot = analyse(d, all_years, weights, eligible)
    chosen = choose(table, boot)
    for var in VARIABLES:
        raw = summarize(table, boot, "raw", var)
        sens = summarize(table, boot, "anomaly_no_wk52_53", var)
        lit = summarize(table, boot, "anomaly_minus_mean", var)
        chosen[var]["raw_peak_lag"] = raw["peak"]
        chosen[var]["raw_peak_corr"] = round(float(raw["t"].loc[raw["peak"], "pooled_corr"]), 3)
        chosen[var]["raw_tied_lags"] = raw["tied"]
        chosen[var]["no_wk52_53_meaningful"] = sens["meaningful"]
        chosen[var]["minus_mean_peak_lag"] = lit["peak"]

    table.round(4).to_csv(OUT_DIR / "lag_correlations.csv", index=False)
    per_county.round(4).to_csv(OUT_DIR / "per_county_correlations.csv", index=False)

    config = {
        "description": "Chosen weather lags for WNV visualizations (not used by modeling). "
                       "Lag k = weather from k weeks before the week a case was reported. "
                       "Rebuild with: python lag_analysis/lag_correlation.py",
        "generated": date.today().isoformat(),
        "source": DATA.relative_to(ROOT).as_posix(),
        "case_years_used": [int(all_years.min()), int(all_years.max())],
        "excluded_year": HOLDOUT_YEAR,
        "choice_version": CHOICE_VERSION,
        "min_case_weeks_per_county": MIN_CASE_WEEKS,
        "counties_in_per_county_summary": eligible,
        "lags": {var: c["lag_weeks"] for var, c in chosen.items()},
        "details": chosen,
    }
    (OUT_DIR / "chosen_lags.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    plot(table, chosen, len(eligible), OUT_DIR / "lag_correlation.png")

    for version in ["raw", "anomaly", "anomaly_minus_mean", "anomaly_no_wk52_53"]:
        print(f"\n== {version}: pooled (county median) ==")
        t = table[table["version"] == version]
        print(t.assign(s=t["pooled_corr"].map("{:+.3f}".format) + " ("
                       + t["county_median"].map("{:+.3f}".format) + ")")
              .pivot(index="lag_weeks", columns="variable", values="s").to_string())
    print(f"\nPer-county summaries use {len(eligible)} counties with >= {MIN_CASE_WEEKS} "
          "case weeks.")
    print("Chosen:", json.dumps(config["lags"]))
    for var, c in chosen.items():
        print(f"  {var}: {c['lag_weeks']} wk ({c['basis']}). {c['reason']}")
    print(f"\nWrote {OUT_DIR.relative_to(ROOT).as_posix()}/: chosen_lags.json, "
          "lag_correlations.csv, per_county_correlations.csv, lag_correlation.png")


if __name__ == "__main__":
    # --plot-only: restyle/redraw the figure from outputs/ without recomputing anything.
    if "--plot-only" in sys.argv[1:]:
        plot_from_saved_outputs()
    else:
        main()
