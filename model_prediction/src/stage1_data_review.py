"""Stage 1 data review (ANALYSIS_PLAN.md Sections 2-4, 10). No models are fitted here.

Reads (read-only):
  ../data/processed/ca_wnv_weather_weekly.csv
  ../data/raw/download_log.csv
  ../data/raw/wnv_human_cases.csv   (only rows with Year 2006-2025, to cross-check case totals)

Writes: model_prediction/outputs/stage1/*

No-peeking rule: case columns are only ever loaded for MMWR years 2006-2025. For 2026 the
script loads only key and weather columns (to confirm lags can be built for Stage 3); the
case columns for 2026 are never read into memory.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MP = HERE.parent                      # model_prediction/
ROOT = MP.parent                      # project root
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
LOG = ROOT / "data" / "raw" / "download_log.csv"
RAW_WNV = ROOT / "data" / "raw" / "wnv_human_cases.csv"
OUT = MP / "outputs" / "stage1"
OUT.mkdir(parents=True, exist_ok=True)

SEASONS = list(range(2006, 2026))     # Section 2: 2006-2025
WK_LO, WK_HI = 22, 44                 # Section 2: on-season window
MAXLAG = 16                           # Section 4
CASE_COLS = {"wnv_cases", "incidence_per_100k"}
KEYS = ["county", "fips", "mmwr_year", "mmwr_week", "week_start", "n_days"]
WEATHER = ["tavg", "sph", "prcp_total"]
LINES: list[str] = []                 # plain-text summary collected as we go


def say(s: str = "") -> None:
    print(s)
    LINES.append(s)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- 1. provenance
def provenance() -> dict:
    st = DATA.stat()
    log = pd.read_csv(LOG)
    by_src = (log.groupby("source")["downloaded_utc"]
                 .agg(first="min", last="max", n="count").reset_index())
    wnv_row = log[log["source"] == "wnv"].iloc[0]
    prov = {
        "processed_csv": str(DATA.relative_to(ROOT)).replace("\\", "/"),
        "processed_csv_bytes": st.st_size,
        "processed_csv_sha256": sha256(DATA),
        "processed_csv_last_modified_local": pd.Timestamp(st.st_mtime, unit="s", tz="UTC")
            .tz_convert("America/New_York").isoformat(),
        "build_date_note": "No build log exists in data/processed or data/raw; the build date "
                           "is taken from the file's last-modified time.",
        "cdph_download_utc": wnv_row["downloaded_utc"],
        "cdph_url": wnv_row["url"],
        "download_log_by_source": by_src.to_dict(orient="records"),
    }
    by_src.to_csv(OUT / "download_dates_by_source.csv", index=False)
    say("== 1. Provenance ==")
    say(f"Processed CSV last modified: {prov['processed_csv_last_modified_local']}")
    say(f"Processed CSV SHA-256: {prov['processed_csv_sha256']}")
    say(f"CDPH WNV case file downloaded (UTC): {prov['cdph_download_utc']}")
    for r in by_src.itertuples():
        say(f"  {r.source:<18} {r.n:>4} downloads, {r.first} .. {r.last}")
    return prov


# ---------------------------------------------------------------- 2. load
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    header = pd.read_csv(DATA, nrows=0).columns.tolist()
    noncase = [c for c in header if c not in CASE_COLS]
    w = pd.read_csv(DATA, usecols=noncase, dtype={"fips": str})
    # Case columns: read, then keep 2006-2025 only, immediately.
    c = pd.read_csv(DATA, usecols=["fips", "mmwr_year", "mmwr_week"] + sorted(CASE_COLS),
                    dtype={"fips": str})
    c = c[c["mmwr_year"].between(SEASONS[0], SEASONS[-1])].copy()
    return w, c


# ---------------------------------------------------------------- 3. lags
def lag_check(w: pd.DataFrame) -> pd.DataFrame:
    say("\n== 3. Can lags 0-16 be built for every on-season week? ==")
    w = w.sort_values(["fips", "mmwr_year", "mmwr_week"]).reset_index(drop=True)
    w["week_start"] = pd.to_datetime(w["week_start"])
    # Contiguity: each county's rows must be consecutive weeks 7 days apart.
    gap = w.groupby("fips")["week_start"].diff().dt.days
    n_gaps = int((gap.dropna() != 7).sum())
    say(f"Rows: {len(w):,}; counties: {w['fips'].nunique()}; years: "
        f"{w['mmwr_year'].min()}-{w['mmwr_year'].max()}")
    say(f"Non-7-day steps between consecutive county rows: {n_gaps}")
    dup = int(w.duplicated(["fips", "mmwr_year", "mmwr_week"]).sum())
    say(f"Duplicate county-weeks: {dup}")

    w["hum"] = w["sph"] * 1000.0
    base = {"tavg": "tavg", "hum": "hum", "prcp_total": "prcp_total"}
    g = w.groupby("fips", sort=False)
    complete = np.ones(len(w), dtype=bool)
    for name, col in base.items():
        for L in range(MAXLAG + 1):
            s = g[col].shift(L)
            complete &= s.notna().to_numpy()
            # lag date must be exactly 7*L days earlier (guards against hidden gaps)
            d = g["week_start"].shift(L)
            complete &= ((w["week_start"] - d).dt.days == 7 * L).fillna(False).to_numpy()
    w["lags_complete"] = complete

    # Cross-check our shifted lags against the pipeline's own lag columns.
    mism = {}
    for v in ["tavg", "prcp_total", "sph"]:
        for L in [1, 2, 3, 4, 6, 8]:
            mine = g[v].shift(L)
            theirs = w[f"{v}_lag{L}"]
            ok = mine.notna() & theirs.notna()
            mism[f"{v}_lag{L}"] = float(np.nanmax(np.abs(mine[ok] - theirs[ok]))) if ok.any() else np.nan
    say("Max |our shift - pipeline lag column| (should be ~0): "
        + ", ".join(f"{k}={v:.2g}" for k, v in mism.items()))

    on = w[w["mmwr_week"].between(WK_LO, WK_HI)]
    tab = (on.groupby("mmwr_year")
             .agg(on_season_county_weeks=("lags_complete", "size"),
                  lags_complete=("lags_complete", "sum"),
                  min_week=("mmwr_week", "min"), max_week=("mmwr_week", "max"),
                  n_days_lt7=("n_days", lambda s: int((s < 7).sum())))
             .reset_index())
    tab["all_complete"] = tab["on_season_county_weeks"] == tab["lags_complete"]
    tab.to_csv(OUT / "lag_completeness_by_season.csv", index=False)
    a = tab[tab["mmwr_year"].between(SEASONS[0], SEASONS[-1])]
    say(f"2006-2025 on-season county-weeks: {a['on_season_county_weeks'].sum():,} "
        f"(expected 58 x 23 x 20 = {58*23*20:,}); with all 51 lagged values: "
        f"{a['lags_complete'].sum():,}")
    say(f"Earliest weather week needed: week {WK_LO - MAXLAG} of the same year, so lags never "
        f"cross into the previous year.")
    say(f"On-season weeks with fewer than 7 days of weather: {int(a['n_days_lt7'].sum())}")
    t26 = tab[tab["mmwr_year"] == 2026]
    if len(t26):
        r = t26.iloc[0]
        say(f"2026 (weather columns only, cases not read): on-season weeks present "
            f"{int(r.min_week)}-{int(r.max_week)}, county-weeks {int(r.on_season_county_weeks)}, "
            f"lag-complete {int(r.lags_complete)}")
    # missingness of the three base weather variables, all years
    miss = w[["tavg", "sph", "prcp_total", "population"]].isna().sum()
    say("Missing values (all rows): " + ", ".join(f"{k}={int(v)}" for k, v in miss.items()))

    # Sensitivity S8 (approved 2026-11-13): drought index usdm_dsci, lags 0-16
    dsci_ok = np.ones(len(w), dtype=bool)
    for L in range(MAXLAG + 1):
        dsci_ok &= g["usdm_dsci"].shift(L).notna().to_numpy()
    on8 = w["mmwr_week"].between(WK_LO, WK_HI) & w["mmwr_year"].between(SEASONS[0], SEASONS[-1])
    say(f"S8 drought (usdm_dsci): 2006-2025 on-season county-weeks with all 17 lags: "
        f"{int(dsci_ok[on8.to_numpy()].sum()):,} of {int(on8.sum()):,}; "
        f"range {w.loc[on8, 'usdm_dsci'].min():.0f}-{w.loc[on8, 'usdm_dsci'].max():.0f}")
    return w


# ---------------------------------------------------------------- 4. outcome features
def outcome_features(w: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    say("\n== 4. Outcome (cases), 2006-2025 ==")
    d = w[w["mmwr_year"].between(SEASONS[0], SEASONS[-1])].merge(
        c, on=["fips", "mmwr_year", "mmwr_week"], how="left", validate="one_to_one")
    assert d["wnv_cases"].notna().all(), "missing case values"
    d["on"] = d["mmwr_week"].between(WK_LO, WK_HI)

    # cross-check with raw CDPH file (2006-2025 rows only)
    raw = pd.read_csv(RAW_WNV)
    raw = raw[raw["Year"].between(SEASONS[0], SEASONS[-1])]
    raw_tot = raw.groupby("Year")["Reported Positive Cases"].sum()
    proc_tot = d.groupby("mmwr_year")["wnv_cases"].sum()
    diff = (proc_tot - raw_tot.reindex(proc_tot.index).fillna(0))
    say(f"Processed vs raw CDPH annual totals, max |difference| over 2006-2025: "
        f"{int(diff.abs().max())}")
    n_wk = d.groupby("mmwr_year")["mmwr_week"].max()
    w53 = raw[(raw["Week"] == 53) & raw["Year"].map(lambda y: n_wk.get(y, 52) < 53)]
    w53_tot = w53.groupby("Year")["Reported Positive Cases"].sum()
    explained = bool((diff[diff != 0].abs() == w53_tot.reindex(diff[diff != 0].index)).all())
    say(f"  Raw rows labelled Week 53 in years with no MMWR week 53: {int(w53_tot.sum())} cases "
        f"({', '.join(f'{y}:{v}' for y, v in w53_tot.items())}); these explain all differences: "
        f"{explained}. They are outside weeks 22-44, so the on-season outcome is unaffected.")
    raw_on = raw[raw["Week"].between(WK_LO, WK_HI)]["Reported Positive Cases"].sum()

    season = (d.groupby("mmwr_year")
                .apply(lambda x: pd.Series({
                    "cases_all_weeks": int(x["wnv_cases"].sum()),
                    "cases_on_season": int(x.loc[x["on"], "wnv_cases"].sum()),
                    "peak_week": int(x.loc[x["on"]].groupby("mmwr_week")["wnv_cases"].sum().idxmax()),
                    "counties_with_cases": int(x.loc[x["on"]].groupby("fips")["wnv_cases"].sum().gt(0).sum()),
                }), include_groups=False)
                .reset_index())
    season["share_on_season"] = season["cases_on_season"] / season["cases_all_weeks"]
    season.to_csv(OUT / "season_totals.csv", index=False)
    on = d[d["on"]].copy()
    tot = on["wnv_cases"].sum()
    say(f"On-season cases 2006-2025: {tot:,} of {d['wnv_cases'].sum():,} "
        f"({tot / d['wnv_cases'].sum():.1%} of all reported cases fall in weeks 22-44); "
        f"raw CDPH on-season total {int(raw_on):,} (match: {int(raw_on) == int(tot)})")
    say(f"Share of each season's cases inside weeks 22-44: min "
        f"{season['share_on_season'].min():.0%} ({int(season.loc[season['share_on_season'].idxmin(), 'mmwr_year'])}), "
        f"median {season['share_on_season'].median():.0%}, max {season['share_on_season'].max():.0%}")
    per = season.groupby(pd.cut(season["mmwr_year"], [2005, 2012, 2019, 2025]),
                         observed=True)["share_on_season"].median()
    say(f"  Trend: correlation of share inside weeks 22-44 with year = "
        f"{np.corrcoef(season['mmwr_year'], season['share_on_season'])[0, 1]:.2f}; median share "
        + ", ".join(f"{int(k.left) + 1}-{int(k.right)}: {v:.0%}" for k, v in per.items())
        + " (cases are dated by week REPORTED; later reporting pushes cases past week 44)")
    late = d[d["mmwr_week"].between(45, 53)].groupby("mmwr_year")["wnv_cases"].sum()
    say(f"Cases reported in weeks 45-53 per season: median {late.median():.0f}, max "
        f"{late.max()} ({late.idxmax()})")
    st = season["cases_on_season"]
    say(f"Season totals: min {st.min()} ({int(season.loc[st.idxmin(), 'mmwr_year'])}), "
        f"median {st.median():.0f}, max {st.max()} ({int(season.loc[st.idxmax(), 'mmwr_year'])}); "
        f"max/min ratio {st.max() / st.min():.1f}; coefficient of variation {st.std() / st.mean():.2f}")
    srt = season.assign(dist=(st - st.median()).abs()).sort_values(["dist", "mmwr_year"])
    say(f"Seasons closest to the median total (for Figure 2): "
        f"{', '.join(str(int(y)) for y in srt['mmwr_year'].head(2))}")
    say(f"Statewide peak week range: {season['peak_week'].min()}-{season['peak_week'].max()} "
        f"(median {season['peak_week'].median():.0f})")

    # zeros and dispersion
    z = (on["wnv_cases"] == 0).mean()
    say(f"On-season county-weeks with zero cases: {z:.1%}")
    vc = on["wnv_cases"].value_counts().sort_index()
    vc.rename("n_county_weeks").to_csv(OUT / "weekly_count_distribution.csv")
    say(f"Largest single county-week count: {int(on['wnv_cases'].max())}")

    county = (on.groupby(["county", "fips"])
                .agg(cases=("wnv_cases", "sum"), mean=("wnv_cases", "mean"),
                     var=("wnv_cases", "var"), zero_share=("wnv_cases", lambda s: (s == 0).mean()),
                     seasons_with_cases=("wnv_cases", lambda s: 0),
                     pop_median=("population", "median"))
                .reset_index())
    swc = on.groupby(["fips", "mmwr_year"])["wnv_cases"].sum().gt(0).groupby("fips").sum()
    county["seasons_with_cases"] = county["fips"].map(swc)
    county["incidence_per_100k_per_season"] = county["cases"] / 20 / county["pop_median"] * 1e5
    county["var_to_mean"] = county["var"] / county["mean"].replace(0, np.nan)
    county = county.sort_values("cases", ascending=False).reset_index(drop=True)
    county["cum_share"] = county["cases"].cumsum() / county["cases"].sum()
    county.to_csv(OUT / "county_burden.csv", index=False)
    top11 = county.head(11)
    say(f"Counties with zero on-season cases in all 20 seasons: "
        f"{int((county['cases'] == 0).sum())} ({', '.join(county.loc[county['cases'] == 0, 'county'])})")
    say(f"Counties with cases in <=2 of 20 seasons: {int((county['seasons_with_cases'] <= 2).sum())}")
    say(f"11 highest-burden counties (Figure 1): {', '.join(top11['county'])}; "
        f"together {top11['cases'].sum() / county['cases'].sum():.1%} of on-season cases")
    say(f"Top 5 counties hold {county['cum_share'].iloc[4]:.1%} of on-season cases")
    vm = county.loc[county["cases"] >= 50, "var_to_mean"]
    say(f"Variance/mean of weekly counts, counties with >=50 cases: median {vm.median():.1f}, "
        f"range {vm.min():.1f}-{vm.max():.1f} (1 = Poisson; >1 = overdispersed)")

    # leave-one-season-out: counties whose training set would have zero cases
    cs = on.groupby(["fips", "mmwr_year"])["wnv_cases"].sum().unstack(fill_value=0)
    loso_zero = {int(y): int(((cs.sum(axis=1) - cs[y]) == 0).sum()) for y in cs.columns}
    say(f"In leave-one-season-out training sets, counties with zero training cases: "
        f"{min(loso_zero.values())}-{max(loso_zero.values())} per fold")

    # seasonal profile: statewide mean by week; and peak timing in top counties
    prof = on.groupby("mmwr_week")["wnv_cases"].sum() / 20
    prof.rename("mean_statewide_cases_per_season").to_csv(OUT / "seasonal_profile_statewide.csv")
    pk = []
    for f in top11["fips"]:
        x = on[on["fips"] == f].groupby("mmwr_week")["wnv_cases"].sum()
        cen = float((x.index * x).sum() / x.sum())
        pk.append({"county": county.set_index("fips").loc[f, "county"], "fips": f,
                   "peak_week_pooled": int(x.idxmax()), "case_weighted_mean_week": round(cen, 1)})
    pk = pd.DataFrame(pk)
    pk.to_csv(OUT / "seasonal_timing_top11.csv", index=False)
    say("Seasonal timing in the 11 top counties (case-weighted mean week): "
        + ", ".join(f"{r.county} {r.case_weighted_mean_week}" for r in pk.itertuples()))

    # how much of county-week variation is between seasons vs within the seasonal cycle
    on["clim"] = on.groupby(["fips", "mmwr_week"])["wnv_cases"].transform("mean")
    big = on[on["fips"].isin(top11["fips"])]
    r2 = 1 - ((big["wnv_cases"] - big["clim"]) ** 2).sum() / \
        ((big["wnv_cases"] - big["wnv_cases"].mean()) ** 2).sum()
    say(f"Top-11 counties: share of weekly-count variance explained by each county's average "
        f"seasonal curve (in-sample, descriptive only): {r2:.1%}")

    # population
    pop = d.groupby("mmwr_year")["pop_carried_forward"].mean()
    cf = ", ".join(f"{y}:{v:.0%}" for y, v in pop.items() if v > 0)
    say(f"Population carried forward (share of rows) by year, 2006-2025: {cf or 'none'}")
    py = d[d["mmwr_week"] == WK_LO].groupby("mmwr_year")["population"].sum()
    say(f"Statewide population: {py.iloc[0]/1e6:.1f}M (2006) to {py.iloc[-1]/1e6:.1f}M (2025); "
        f"smallest county median population {county['pop_median'].min():,.0f}, largest "
        f"{county['pop_median'].max():,.0f}")
    return d


# ---------------------------------------------------------------- 5. weather features
def weather_features(d: pd.DataFrame) -> None:
    say("\n== 5. Weather predictors, 2006-2025 ==")
    d = d.copy()
    d["hum"] = d["sph"] * 1000
    vars_ = {"tavg": "Temperature (tavg, C)", "hum": "Humidity (sph x 1000, g/kg)",
             "prcp_total": "Precipitation (prcp_total, mm/week)"}
    lagwin = d[d["mmwr_week"].between(WK_LO - MAXLAG, WK_HI)]   # weeks 6-44: all weather used
    on = d[d["mmwr_week"].between(WK_LO, WK_HI)]
    rows = []
    for v, lab in vars_.items():
        for nm, x in [("weeks_6_44", lagwin[v]), ("weeks_22_44", on[v])]:
            q = x.quantile([0, .05, .25, .5, .75, .95, 1]).to_numpy()
            rows.append({"variable": v, "window": nm, "mean": x.mean(), "sd": x.std(),
                         "min": q[0], "p05": q[1], "p25": q[2], "median": q[3], "p75": q[4],
                         "p95": q[5], "max": q[6], "share_zero": float((x == 0).mean())})
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "weather_summary.csv", index=False)
    for r in summ.itertuples():
        say(f"{r.variable:<11} {r.window}: median {r.median:.2f}, 5-95% {r.p05:.2f}..{r.p95:.2f}, "
            f"zeros {r.share_zero:.0%}")

    # Seasonal share of weather variation: county x week-of-year average vs anomaly
    rows = []
    for v in vars_:
        clim = lagwin.groupby(["fips", "mmwr_week"])[v].transform("mean")
        anom = lagwin[v] - clim
        tot = lagwin[v].var()
        rows.append({"variable": v, "share_variance_seasonal_plus_county": 1 - anom.var() / tot,
                     "anomaly_sd": anom.std()})
    sv = pd.DataFrame(rows)
    sv.to_csv(OUT / "weather_seasonal_share.csv", index=False)
    say("Share of weather variation (weeks 6-44) that is just county + time of year: "
        + ", ".join(f"{r.variable} {r.share_variance_seasonal_plus_county:.0%} "
                    f"(anomaly SD {r.anomaly_sd:.2f})" for r in sv.itertuples()))

    # Correlation between neighbouring lags (within county, same year), and between variables
    g = d.sort_values(["fips", "mmwr_year", "mmwr_week"]).groupby(["fips", "mmwr_year"])
    rows = []
    for v in vars_:
        for L in [1, 2, 4, 8, 16]:
            s = g[v].shift(L)
            m = d["mmwr_week"].between(WK_LO, WK_HI) & s.notna()
            rows.append({"variable": v, "lag": L, "corr_with_lag0": d.loc[m, v].corr(s[m])})
    ac = pd.DataFrame(rows)
    ac.to_csv(OUT / "weather_lag_correlation.csv", index=False)
    say("Correlation of on-season weather with itself L weeks earlier: "
        + "; ".join(f"{v}: " + ", ".join(f"L{r.lag}={r.corr_with_lag0:.2f}"
                                          for r in ac[ac.variable == v].itertuples())
                    for v in vars_))
    cm = lagwin[list(vars_)].corr()
    clim = lagwin.groupby(["fips", "mmwr_week"])[list(vars_)].transform("mean")
    am = (lagwin[list(vars_)] - clim).corr()
    pd.concat({"raw": cm, "anomaly": am}).to_csv(OUT / "weather_cross_correlation.csv")
    say(f"Correlation temperature-humidity: raw {cm.loc['tavg', 'hum']:.2f}, after removing "
        f"county seasonal averages {am.loc['tavg', 'hum']:.2f}; temperature-precip raw "
        f"{cm.loc['tavg', 'prcp_total']:.2f}, anomaly {am.loc['tavg', 'prcp_total']:.2f}")

    # Interannual variation in the top counties: season-mean on-season temperature range
    yr = on.groupby(["mmwr_year"])[["tavg", "hum", "prcp_total"]].mean()
    yr.to_csv(OUT / "weather_statewide_season_means.csv")
    say(f"Statewide on-season mean temperature by season: range {yr['tavg'].min():.2f}-"
        f"{yr['tavg'].max():.2f} C (SD {yr['tavg'].std():.2f})")


# ---------------------------------------------------------------- 6. figures
def figures(d: pd.DataFrame) -> None:
    os.environ.setdefault("MPLCONFIGDIR", str(MP / ".cache" / "mpl"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, muted, accent = "#1f2933", "#6b7280", "#2563eb"
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": muted, "axes.labelcolor": ink, "xtick.color": muted,
                         "ytick.color": muted, "figure.dpi": 130})

    s = pd.read_csv(OUT / "season_totals.csv")
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.bar(s["mmwr_year"], s["cases_on_season"], color=accent, width=0.7)
    ax.set_ylabel("On-season cases\n(weeks 22-44)")
    ax.set_xticks(s["mmwr_year"][::2])
    ax.set_title("Season totals vary about tenfold between years", loc="left", color=ink)
    fig.tight_layout()
    fig.savefig(OUT / "fig_s1_season_totals.png")
    plt.close(fig)

    on = d[d["mmwr_week"].between(WK_LO, WK_HI)]
    piv = on.pivot_table(index="mmwr_week", columns="mmwr_year", values="wnv_cases", aggfunc="sum")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    for y in piv.columns:
        ax.plot(piv.index, piv[y], color=muted, lw=0.7, alpha=0.5)
    ax.plot(piv.index, piv.mean(axis=1), color=accent, lw=2.2, label="20-season average")
    ax.set_xlabel("MMWR week")
    ax.set_ylabel("Statewide cases per week")
    ax.set_title("Same seasonal shape every year, very different heights (grey = one season)",
                 loc="left", color=ink)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_s2_seasonal_curves.png")
    plt.close(fig)


def main() -> None:
    say(f"Python {sys.version.split()[0]}; pandas {pd.__version__}; numpy {np.__version__}")
    prov = provenance()
    w, c = load()
    w = lag_check(w)
    d = outcome_features(w, c)
    weather_features(d)
    figures(d)
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2, default=str))
    (OUT / "data_review_log.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
