"""Stage 1 data review for the forecasting study (model_forecast/). No models are fitted here.

Reads (read-only):
  ../data/processed/ca_wnv_weather_weekly.csv
  ../data/raw/ca_counties.gpkg        (Census cartographic boundaries, already on disk; used to
                                       build county adjacency for the neighbourhood terms)

Writes: model_forecast/outputs/stage1/*

No-peeking rule: case values are only ever kept for MMWR years 2006-2025. The CSV is read in
chunks and 2026 rows have their case column dropped inside each chunk, before any use. For
2026 only keys and weather are kept (to check that 2026 forecasts' inputs exist structurally).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MF = HERE.parent                          # model_forecast/
ROOT = MF.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
SHAPES = ROOT / "data" / "raw" / "ca_counties.gpkg"
OUT = MF / "outputs" / "stage1"
OUT.mkdir(parents=True, exist_ok=True)

SEASONS = list(range(2006, 2026))
WK_LO, WK_HI = 22, 44
HORIZONS = [1, 2, 4]
WIN = 4                                   # length of the "recent window" summarised here
MAXLAG_W = 16
TOP11 = ["Los Angeles", "Orange", "Kern", "Stanislaus", "Riverside", "Fresno", "Butte",
         "San Bernardino", "Sacramento", "Tulare", "San Joaquin"]   # model_prediction Q4
LINES: list[str] = []


def say(s: str = "") -> None:
    print(s)
    LINES.append(s)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


# ------------------------------------------------------------------ load
def load() -> pd.DataFrame:
    cols = ["county", "fips", "mmwr_year", "mmwr_week", "week_start", "tavg", "sph",
            "prcp_total", "population", "wnv_cases"]
    parts = []
    for ch in pd.read_csv(DATA, usecols=cols, dtype={"county": str, "fips": str},
                          chunksize=5000):
        ch.loc[ch["mmwr_year"] >= 2026, "wnv_cases"] = np.nan     # 2026 cases never kept
        parts.append(ch)
    d = pd.concat(parts, ignore_index=True)
    d["week_start"] = pd.to_datetime(d["week_start"])
    d = d.sort_values(["county", "week_start"]).reset_index(drop=True)
    d["t"] = d.groupby("county").cumcount()                       # weekly time index
    return d


# ------------------------------------------------------------------ adjacency
def adjacency(counties: list[str]) -> dict[str, list[str]]:
    import geopandas as gpd
    g = gpd.read_file(SHAPES).to_crs(3310)                       # California Albers (metres)
    g = g.set_index("county").loc[counties]
    geoms = g.geometry
    nb_touch, nb_buf = {}, {}
    for c in counties:
        others = [o for o in counties if o != c]
        nb_touch[c] = [o for o in others if geoms[c].intersects(geoms[o])]
        b = geoms[c].buffer(100)                                  # 100 m tolerance for slivers
        nb_buf[c] = [o for o in others if b.intersects(geoms[o])]
    diff = {c: sorted(set(nb_buf[c]) ^ set(nb_touch[c])) for c in counties}
    diff = {c: v for c, v in diff.items() if v}
    rows = [(c, o) for c in counties for o in nb_touch[c]]
    pd.DataFrame(rows, columns=["county", "neighbour"]).to_csv(OUT / "adjacency.csv", index=False)
    deg = pd.Series({c: len(nb_touch[c]) for c in counties}, name="n_neighbours")
    say("== 2. County adjacency (queen contiguity, shared boundary point or edge) ==")
    say(f"Source: {SHAPES.relative_to(ROOT).as_posix()} (Census cartographic boundary 2023, "
        f"1:500k, built by the project pipeline from cb_2023_us_county_500k.zip); "
        f"SHA-256 {sha256(SHAPES)}")
    say(f"Pairs (each direction): {len(rows)}; symmetric: "
        f"{all(c in nb_touch[o] for c, o in rows)}")
    say(f"Neighbours per county: min {deg.min()} ({', '.join(deg[deg == deg.min()].index)}), "
        f"median {deg.median():.0f}, max {deg.max()} ({', '.join(deg[deg == deg.max()].index)})")
    say(f"Counties with no neighbour: {int((deg == 0).sum())}")
    say(f"Differences with a 100 m tolerance: {diff if diff else 'none'}")
    # connectivity
    seen, todo = set(), [counties[0]]
    while todo:
        c = todo.pop()
        if c not in seen:
            seen.add(c); todo += nb_touch[c]
    say(f"Graph connected (every county reachable): {len(seen) == len(counties)}")
    say(f"San Francisco's neighbours: {nb_touch.get('San Francisco')}; "
        f"Marin's: {nb_touch.get('Marin')}")
    return nb_touch


# ------------------------------------------------------------------ features
def add_features(d: pd.DataFrame, nb: dict[str, list[str]]) -> pd.DataFrame:
    y = d.pivot(index="t", columns="county", values="wnv_cases")      # time x county
    yw = y.rolling(WIN, min_periods=WIN).sum()                         # sum of weeks s-3..s
    A = pd.DataFrame(0.0, index=y.columns, columns=y.columns)
    for c, ns in nb.items():
        A.loc[c, ns] = 1.0
    y_nb = y.fillna(np.nan) @ A.T                                      # neighbours' week sum
    y_nb = pd.DataFrame(y.values @ A.T.values, index=y.index, columns=y.columns)
    yw_nb = pd.DataFrame(yw.values @ A.T.values, index=y.index, columns=y.columns)
    long = lambda m, name: m.stack(future_stack=True).rename(name)
    feats = []
    for h in HORIZONS:
        feats += [long(y.shift(h), f"own1_h{h}"), long(yw.shift(h), f"own4_h{h}"),
                  long(y_nb.shift(h), f"nb1_h{h}"), long(yw_nb.shift(h), f"nb4_h{h}")]
    for k in range(1, 9):
        feats.append(long(y.shift(k), f"lag{k}"))
    f = pd.concat(feats, axis=1).reset_index()
    return d.merge(f, on=["t", "county"], how="left")


def on_season(d: pd.DataFrame) -> pd.DataFrame:
    return d[d.mmwr_year.isin(SEASONS) & d.mmwr_week.between(WK_LO, WK_HI)].copy()


# ------------------------------------------------------------------ sections
def basics(d: pd.DataFrame, o: pd.DataFrame) -> None:
    say("== 1. Data ==")
    say(f"File: {DATA.relative_to(ROOT).as_posix()}  SHA-256 {sha256(DATA)}")
    say(f"Rows {len(d)}; counties {d.county.nunique()}; weeks per county "
        f"{d.groupby('county').size().unique().tolist()}; first {d.week_start.min().date()}, "
        f"last {d.week_start.max().date()}")
    gaps = (d.groupby("county").week_start.diff().dropna().dt.days != 7).sum()
    say(f"Gaps in the weekly series: {gaps}. Years with MMWR week 53: "
        f"{sorted(d[d.mmwr_week == 53].mmwr_year.unique().tolist())}")
    say(f"Last 2026 week in the file: {int(d[d.mmwr_year == 2026].mmwr_week.max())} "
        f"(2026 case values are not read in Stage 1)")
    say(f"On-season county-weeks 2006-2025 (weeks {WK_LO}-{WK_HI}): {len(o)}; cases "
        f"{int(o.wnv_cases.sum())}; zero share {100 * (o.wnv_cases == 0).mean():.1f}%; "
        f"max weekly county count {int(o.wnv_cases.max())}")
    s = d[d.mmwr_year.isin(SEASONS)]
    tot = s.wnv_cases.sum()
    for lo, hi, lab in [(1, 18, "weeks 1-18"), (19, 21, "weeks 19-21"), (22, 44, "weeks 22-44"),
                        (45, 53, "weeks 45-53")]:
        say(f"  share of 2006-2025 cases in {lab}: "
            f"{100 * s[s.mmwr_week.between(lo, hi)].wnv_cases.sum() / tot:.1f}%")
    by_c = o.groupby("county").wnv_cases.sum()
    zero = sorted(by_c[by_c == 0].index)
    say(f"Counties with no on-season case 2006-2025: {len(zero)}: {', '.join(zero)}")
    nseas = o[o.wnv_cases > 0].groupby("county").mmwr_year.nunique().reindex(by_c.index).fillna(0)
    say(f"Counties with cases in <=2 seasons (incl. zero): {int((nseas <= 2).sum())}")
    say(f"Top 11 counties' share of on-season cases: "
        f"{100 * by_c[TOP11].sum() / by_c.sum():.1f}%")
    st = o.groupby("mmwr_year").wnv_cases.sum()
    say(f"Statewide on-season totals: min {int(st.min())} ({st.idxmin()}), median "
        f"{st.median():.0f}, max {int(st.max())} ({st.idxmax()})")
    st.rename("onseason_cases").to_csv(OUT / "season_totals.csv")


def recent_nonzero(o: pd.DataFrame, zero_counties: list[str]) -> None:
    say("\n== 3. How often recent cases are nonzero (on-season county-weeks 2006-2025) ==")
    say("own1 = the county's count in week t-h (the latest week known); own4 = its sum over "
        "weeks t-h-3..t-h; nb1/nb4 = the same summed over adjacent counties.")
    grp = np.where(o.county.isin(TOP11), "top11",
                   np.where(o.county.isin(zero_counties), "no-case counties", "other 39"))
    rows = []
    for h in HORIZONS:
        for f in ["own1", "own4", "nb1", "nb4"]:
            x = o[f"{f}_h{h}"]
            r = {"h": h, "feature": f, "n": int(x.notna().sum()),
                 "pct_nonzero_all": 100 * (x > 0).mean()}
            for g in ["top11", "other 39", "no-case counties"]:
                r[f"pct_nonzero_{g}"] = 100 * (x[grp == g] > 0).mean()
            # share of this week's case-positive county-weeks that had a nonzero feature
            pos = o.wnv_cases > 0
            r["pct_of_positive_weeks_with_nonzero_feature"] = 100 * (x[pos] > 0).mean()
            r["P(case>0 | feature>0)"] = 100 * pos[x > 0].mean()
            r["P(case>0 | feature=0)"] = 100 * pos[x == 0].mean()
            rows.append(r)
    t = pd.DataFrame(rows)
    t.round(2).to_csv(OUT / "recent_cases_nonzero.csv", index=False)
    for r in t.itertuples(index=False):
        say(f"  h={r.h} {r.feature}: nonzero {r.pct_nonzero_all:5.1f}% of county-weeks "
            f"(top11 {r[4]:5.1f}%, other {r[5]:4.1f}%, no-case {r[6]:4.1f}%); "
            f"{r[7]:5.1f}% of case weeks had it nonzero; P(case|>0) {r[8]:4.1f}% vs "
            f"P(case|=0) {r[9]:4.1f}%")


def acf(o: pd.DataFrame) -> None:
    say("\n== 4. Autocorrelation of weekly cases within county, lags 1-8 ==")
    say("Pearson correlation of log(1+cases) in week t (t in weeks 22-44) with week t-k, "
        "within county, pooled over 2006-2025. 'Deseasonalized' first subtracts the county's "
        "2006-2025 mean for that MMWR week from both. Counties with >=50 on-season cases.")
    o = o.copy()
    by_c = o.groupby("county").wnv_cases.sum()
    keep = by_c[by_c >= 50].index.tolist()
    rows = []
    # deseasonalize: county x week mean of log1p over 2006-2025, any week (lags reach < wk 22)
    for c in keep:
        oc = o[o.county == c]
        for k in range(1, 9):
            a, b = np.log1p(oc.wnv_cases), np.log1p(oc[f"lag{k}"])
            rows.append({"county": c, "lag": k, "r_raw": a.corr(b)})
    t = pd.DataFrame(rows)
    return t, keep


def acf_deseason(d: pd.DataFrame, o: pd.DataFrame, t: pd.DataFrame, keep: list[str]) -> None:
    s = d[d.mmwr_year.isin(SEASONS)].copy()
    s["ly"] = np.log1p(s.wnv_cases)
    norm = s.groupby(["county", "mmwr_week"]).ly.mean().rename("norm")
    s = s.join(norm, on=["county", "mmwr_week"])
    s["anom"] = s.ly - s.norm
    an = s.pivot(index="t", columns="county", values="anom")
    o = o.copy()
    o_idx = o.set_index(["t", "county"]).index
    rows = []
    for c in keep:
        oc = o[o.county == c]
        for k in range(1, 9):
            a = an[c].reindex(oc.t).values
            b = an[c].reindex(oc.t - k).values
            m = ~np.isnan(a) & ~np.isnan(b)
            rows.append({"county": c, "lag": k, "r_deseason": np.corrcoef(a[m], b[m])[0, 1]})
    t = t.merge(pd.DataFrame(rows), on=["county", "lag"])
    t.round(3).to_csv(OUT / "acf_by_county.csv", index=False)
    summ = t.groupby("lag")[["r_raw", "r_deseason"]].agg(["median", "min", "max"])
    summ.round(3).to_csv(OUT / "acf_summary.csv")
    say(f"Counties included: {len(keep)}")
    for k in range(1, 9):
        r = summ.loc[k]
        say(f"  lag {k}: raw median {r[('r_raw', 'median')]:.2f} "
            f"[{r[('r_raw', 'min')]:.2f}, {r[('r_raw', 'max')]:.2f}]; deseasonalized median "
            f"{r[('r_deseason', 'median')]:.2f} [{r[('r_deseason', 'min')]:.2f}, "
            f"{r[('r_deseason', 'max')]:.2f}]")
    top = t[t.county.isin(TOP11) & t.lag.isin([1, 2, 4])].pivot(
        index="county", columns="lag", values=["r_raw", "r_deseason"]).round(2)
    say("  Top 11 counties, lags 1/2/4 (raw | deseasonalized):")
    for c, r in top.iterrows():
        say(f"    {c:15s} {r[('r_raw', 1)]:.2f} {r[('r_raw', 2)]:.2f} {r[('r_raw', 4)]:.2f} | "
            f"{r[('r_deseason', 1)]:.2f} {r[('r_deseason', 2)]:.2f} {r[('r_deseason', 4)]:.2f}")
    return an


def neighbours(o: pd.DataFrame, an: pd.DataFrame, nb: dict[str, list[str]]) -> None:
    say("\n== 5. County counts vs adjacent counties' recent counts ==")
    say("Correlation of log(1+cases in week t) with log(1+sum of adjacent counties' cases over "
        "weeks t-h-3..t-h), pooled over all 58 counties' on-season weeks; and with the "
        "county's own window. 'Deseasonalized' uses each county's MMWR-week anomaly of "
        "log(1+weekly cases) for the outcome, and the mean of the neighbours' anomalies over "
        "the same window for the predictor.")
    rows = []
    a = an.copy()
    a4 = a.rolling(WIN, min_periods=WIN).mean()
    for h in HORIZONS:
        ly = np.log1p(o.wnv_cases)
        r_nb = ly.corr(np.log1p(o[f"nb4_h{h}"]))
        r_own = ly.corr(np.log1p(o[f"own4_h{h}"]))
        # partial-type check: among county-weeks whose own window is 0
        z = o[o[f"own4_h{h}"] == 0]
        p_nb = (z.wnv_cases > 0)[z[f"nb4_h{h}"] > 0].mean()
        p_no = (z.wnv_cases > 0)[z[f"nb4_h{h}"] == 0].mean()
        # deseasonalized
        an_out = np.array([a.at[t, c] for t, c in zip(o.t, o.county)])
        nb_an = []
        for t, c in zip(o.t, o.county):
            ns = nb[c]
            nb_an.append(np.nanmean(a4.loc[t - h, ns].values) if ns and t - h in a4.index
                         else np.nan)
        nb_an = np.array(nb_an)
        own_an = np.array([a4.at[t - h, c] if t - h in a4.index else np.nan
                           for t, c in zip(o.t, o.county)])
        m = ~np.isnan(an_out) & ~np.isnan(nb_an) & ~np.isnan(own_an)
        rows.append({"h": h, "r_raw_neighbours": r_nb, "r_raw_own": r_own,
                     "r_deseason_neighbours": np.corrcoef(an_out[m], nb_an[m])[0, 1],
                     "r_deseason_own": np.corrcoef(an_out[m], own_an[m])[0, 1],
                     "own_window_zero_n": len(z),
                     "P(case>0 | own=0, nb>0) %": 100 * p_nb,
                     "P(case>0 | own=0, nb=0) %": 100 * p_no,
                     "r_own_vs_nb_windows": np.log1p(o[f"own4_h{h}"]).corr(
                         np.log1p(o[f"nb4_h{h}"]))})
    t = pd.DataFrame(rows)
    t.round(3).to_csv(OUT / "neighbour_relation.csv", index=False)
    for r in t.to_dict("records"):
        say(f"  h={r['h']}: raw r neighbours {r['r_raw_neighbours']:.2f}, own "
            f"{r['r_raw_own']:.2f}; deseasonalized neighbours "
            f"{r['r_deseason_neighbours']:.2f}, own {r['r_deseason_own']:.2f}; own vs "
            f"neighbour windows r {r['r_own_vs_nb_windows']:.2f}")
        say(f"        when own window = 0 (n={r['own_window_zero_n']}): P(case) "
            f"{r['P(case>0 | own=0, nb>0) %']:.1f}% if neighbours >0 vs "
            f"{r['P(case>0 | own=0, nb=0) %']:.1f}% if neighbours = 0")


def coverage(d: pd.DataFrame, o: pd.DataFrame) -> None:
    say("\n== 6. How many county-weeks each horizon's features cover ==")
    rows = []
    for h in HORIZONS:
        need_case = [f"own1_h{h}", f"own4_h{h}", f"nb1_h{h}", f"nb4_h{h}"]
        ok_case = o[need_case].notna().all(axis=1)
        # weather lags h..16 exist if t-16 >= 0
        ok_w = (o.t - MAXLAG_W) >= 0
        earliest_case_week = WK_LO - h - (WIN - 1)
        rows.append({"h": h, "scored_county_weeks": len(o),
                     "with_all_case_features": int(ok_case.sum()),
                     "with_weather_lags_h_to_16": int(ok_w.sum()),
                     "weather_lags_used": f"{h}-16 ({MAXLAG_W - h + 1} lags)",
                     "latest_case_week_used_for_week_t": f"t-{h}",
                     "earliest_week_reached_for_week_22": earliest_case_week})
    # 2026: structural check (rows exist), case values not read
    d26 = d[(d.mmwr_year == 2026)]
    last = int(d26.mmwr_week.max())
    for h in HORIZONS:
        scored = list(range(WK_LO, last - 4 + 1))
        need_weeks = sorted({w - k for w in scored for k in range(h, h + WIN)} |
                            {w - k for w in scored for k in range(h, MAXLAG_W + 1)})
        have = set(d26.mmwr_week.unique())
        rows.append({"h": h, "scored_county_weeks": 58 * len(scored),
                     "with_all_case_features": "rows exist" if set(need_weeks) <= have else "MISSING",
                     "with_weather_lags_h_to_16":
                         int(d26[d26.mmwr_week.isin(need_weeks)].tavg.notna().sum() > 0),
                     "weather_lags_used": f"{h}-16",
                     "latest_case_week_used_for_week_t": f"2026 weeks {WK_LO}-{last - 4}: "
                                                         f"cases up to week {last - 4 - h}",
                     "earliest_week_reached_for_week_22": min(need_weeks)})
    t = pd.DataFrame(rows)
    t.insert(0, "set", ["2006-2025"] * 3 + ["2026 final test"] * 3)
    t.to_csv(OUT / "feature_coverage.csv", index=False)
    for r in t.to_dict("records"):
        say(f"  {r['set']}, h={r['h']}: {r['scored_county_weeks']} scored county-weeks; case "
            f"features {r['with_all_case_features']}; weather lags {r['weather_lags_used']}; "
            f"{r['latest_case_week_used_for_week_t']}; earliest week reached "
            f"{r['earliest_week_reached_for_week_22']}")


def breakers(d: pd.DataFrame, o: pd.DataFrame, nb: dict[str, list[str]],
             zero_counties: list[str]) -> None:
    say("\n== 7. Things that could break a model ==")
    by_c = o.groupby("county").wnv_cases.sum()
    # folds where a county has zero training cases
    z_per_fold = []
    for y in SEASONS:
        tr = o[o.mmwr_year != y].groupby("county").wnv_cases.sum()
        z_per_fold.append(int((tr == 0).sum()))
    say(f"(a) {len(zero_counties)} counties never had an on-season case; with one season held "
        f"out, {min(z_per_fold)}-{max(z_per_fold)} counties have zero training cases. A free "
        f"per-county parameter (fixed effect; hhh4 'fe' county intercepts) would diverge to "
        f"-infinity; shrunk (random) county effects are needed in G, S and H; for L the county "
        f"category with no positive rows can only be split off as 'all zeros'.")
    fwd = []
    for y in range(2011, 2026):
        tr = o[o.mmwr_year < y].groupby("county").wnv_cases.sum()
        fwd.append(int((tr == 0).sum()))
    say(f"    Forward-in-time folds (test 2011-2025): {min(fwd)}-{max(fwd)} counties have zero "
        f"training cases (2011 fold trains on 2006-2010 only).")
    nb_zero = [c for c in nb if all(by_c.get(n, 0) == 0 for n in nb[c])]
    say(f"(b) Counties all of whose neighbours had no on-season case: "
        f"{nb_zero if nb_zero else 'none'}")
    zz = [c for c in zero_counties if all(by_c.get(n, 0) == 0 for n in nb[c])]
    say(f"    No-case counties whose neighbours also had none: {zz if zz else 'none'}")
    # recent-case feature is nearly constant (all zero) for many counties
    for h in HORIZONS:
        allzero = o.groupby("county")[f"own4_h{h}"].apply(lambda x: (x > 0).sum())
        say(f"(c) h={h}: counties whose own recent-case window is never nonzero on-season: "
            f"{int((allzero == 0).sum())}; nonzero in <10 county-weeks: "
            f"{int((allzero < 10).sum())}")
    # extreme values of the recent-case features
    for h in HORIZONS:
        say(f"(d) h={h}: own4 max {int(o[f'own4_h{h}'].max())}, 99th pct "
            f"{o[f'own4_h{h}'].quantile(.99):.0f}; nb4 max {int(o[f'nb4_h{h}'].max())}, "
            f"99th pct {o[f'nb4_h{h}'].quantile(.99):.0f}. log1p() keeps these in range.")
    # overdispersion among counties with cases
    g = o.groupby("county").wnv_cases.agg(["mean", "var", "sum"])
    g = g[g["sum"] >= 50]
    say(f"(e) Over-dispersion: variance/mean of weekly on-season counts in counties with >=50 "
        f"cases: {(g['var'] / g['mean']).min():.1f}-{(g['var'] / g['mean']).max():.1f}")
    # population change
    p = d[d.mmwr_year.isin(SEASONS)].groupby("county").population.agg(["min", "max"])
    say(f"(f) Population: smallest {int(p['min'].min())} ({p['min'].idxmin()}), largest "
        f"{int(p['max'].max())} ({p['max'].idxmax()}); largest within-county change "
        f"{(p['max'] / p['min']).max():.2f}x")
    # weeks 19-21 (needed if H simulates from before week 22)
    w = d[d.mmwr_year.isin(SEASONS) & d.mmwr_week.between(19, 21)]
    say(f"(g) Weeks 19-21 (before the scored window): {int(w.wnv_cases.sum())} cases in 20 "
        f"seasons; weeks 1-21: {int(d[d.mmwr_year.isin(SEASONS) & (d.mmwr_week <= 21)].wnv_cases.sum())}")
    # week 53 years: forecast windows cross the year? No: week 22 - 7 >= 1
    say(f"(h) Lag windows never cross a year boundary: the earliest week any feature reaches "
        f"for week 22 is week {WK_LO - 4 - (WIN - 1)} (h=4, 4-week window; weather lag 16 -> "
        f"week 6). Week 53 years (2008, 2014, 2020, 2025) affect only weeks after 44.")
    # reporting delay proxy: share of the year's cases in the window by period
    s = d[d.mmwr_year.isin(SEASONS)]
    share = (s[s.mmwr_week.between(WK_LO, WK_HI)].groupby("mmwr_year").wnv_cases.sum()
             / s.groupby("mmwr_year").wnv_cases.sum())
    say(f"(i) Share of each year's cases falling in weeks 22-44: median "
        f"{100 * share[share.index <= 2012].median():.0f}% (2006-2012) vs "
        f"{100 * share[share.index >= 2020].median():.0f}% (2020-2025). Growing delays "
        f"shift cases later; recent-case features in later seasons are therefore weaker "
        f"early in the season.")
    say("(j) The file holds the final (as of the 2026-10-05 CDPH download) count for each "
        "week, not the count as it stood at the time. A real forecast at week t-h would have "
        "seen fewer cases for the latest weeks (late reports). This study's information rule "
        "cannot reproduce that backfill, so its recent-case features are somewhat "
        "optimistic, most of all at h=1.")
    share.rename("share_in_weeks_22_44").round(3).to_csv(OUT / "onseason_share_by_year.csv")


def main() -> None:
    d = load()
    o0 = on_season(d)
    by_c = o0.groupby("county").wnv_cases.sum()
    zero_counties = sorted(by_c[by_c == 0].index)
    basics(d, o0)
    nb = adjacency(sorted(d.county.unique()))
    d = add_features(d, nb)
    o = on_season(d)
    recent_nonzero(o, zero_counties)
    t, keep = acf(o)
    an = acf_deseason(d, o, t, keep)
    neighbours(o, an, nb)
    coverage(d, o)
    breakers(d, o, nb, zero_counties)
    (OUT / "data_review_log.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    json.dump({"data_csv": DATA.relative_to(ROOT).as_posix(), "data_sha256": sha256(DATA),
               "shapes": SHAPES.relative_to(ROOT).as_posix(), "shapes_sha256": sha256(SHAPES)},
              open(OUT / "provenance.json", "w"), indent=2)


if __name__ == "__main__":
    main()
