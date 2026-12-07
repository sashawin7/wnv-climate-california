"""Stage 2 summary: scores, season bootstrap, decision rules R1-R5, checks C1-C9, run times,
tables, charts and outputs/stage2/REPORT.md (plain-language summary first).

Reads only the finished fold files in outputs/stage2/folds/<window>/ (written by the
stage2_run_*.R scripts), outputs/stage2/c3_H_expected.csv (stage2_c3_hhh4.R) and
outputs/stage2/run_log.txt. Methods: ANALYSIS_PLAN_frozen_2026-12-06.md and STAGE1_PROPOSAL.md
section 5 (scores), 6 (rules R1-R5) and 7 (checks C1-C9); details fixed before any result in
DEVIATIONS.md D13.

  - Stops before computing any score if a *_FAILED.txt exists (C1/C8: stop and ask) or if a
    fold is missing.
  - Main score: NB log score, mean over a season's county-weeks, then over seasons. S (written
    with h = 0) is the reference at every horizon.
  - Season bootstrap: 10,000 resamples of seasons, seed 20261128; one resample matrix per
    testing scheme (20 seasons leave-one-season-out, 15 forward in time), used for every
    comparison in that scheme. Percentile intervals; seasons won and a paired t-test as checks.

Usage:
  python src/stage2_summarize.py            full summary (needs every fold)
  python src/stage2_summarize.py --status   progress and run times only; reads no scores
Environment variable MF_STAGE2_OUT points it at another output folder (used for testing).
"""
from __future__ import annotations

import os
import re
import sys
from datetime import datetime
from pathlib import Path

MF = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("MF_STAGE2_OUT", MF / "outputs" / "stage2"))
os.environ.setdefault("MPLCONFIGDIR", str(MF / ".cache" / "mpl"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

FOLDS = OUT / "folds"
SEED = 20261128
N_BOOT = 10_000
WINDOWS = {"w22_44": (22, 44), "w22_51": (22, 51)}
WIN_LABEL = {"w22_44": "weeks 22-44 (primary)", "w22_51": "weeks 22-51 (secondary)"}
SCHEMES = {"loso": list(range(2006, 2026)), "forward": list(range(2011, 2026))}
SCHEME_LABEL = {"loso": "leave one season out (primary)", "forward": "forward in time"}
HORIZONS = [1, 2, 4]
MAIN = ["G", "L", "E", "H"]
WEATHER = {"GW": "G", "LW": "L", "HW": "H"}
SECONDARY = ["GW", "LW", "HW", "E3"]
MODELS = MAIN + SECONDARY                       # all models with a horizon; S has h = 0
SIMPLICITY = ["G", "H", "L", "E"]               # R4 order, simplest first
LEVEL = {"R1": 0.95, "R2": 1 - 0.05 / 6, "R3": 1 - 0.05 / 3, "R4": 1 - 0.05 / 6, "R5": 0.95}
LABEL = {"S": "S", "G": "G", "L": "L", "E": "E", "H": "H", "GW": "G+W", "LW": "L+W",
         "HW": "H+W", "E3": "E3"}
TOP11_N = 11
LAST_SEASONS_MISSED = [2014, 2025]              # seasons model_prediction missed (R5 note)

# chart tokens: dataviz reference palette (light); categorical slots in fixed order
INK, INK2, GRID, SURF = "#191919", "#666666", "#e4e3df", "#ffffff"
COLOR = {"G": "#257de0", "L": "#f47230", "E": "#00b894", "H": "#f2a600"}

LOG: list[str] = []


def say(s: str = "") -> None:
    print(s)
    LOG.append(s)


# ======================================================================== fold inventory
def expected_folds() -> list[tuple]:
    out = []
    for win in WINDOWS:
        for sch, seasons in SCHEMES.items():
            for y in seasons:
                out.append((win, "S", 0, sch, y))
                for m in MODELS:
                    for h in HORIZONS:
                        out.append((win, m, h, sch, y))
    return out


def base(win, m, h, sch, y) -> Path:
    return FOLDS / win / f"{m}_h{h}_{sch}_{y}"


def inventory() -> tuple[list, list, list, list]:
    exp = expected_folds()
    done = [f for f in exp if Path(f"{base(*f)}_fit.csv").exists()]
    failed = sorted(str(p.relative_to(OUT)) for p in FOLDS.glob("*/*_FAILED.txt"))
    missing = [f for f in exp if f not in set(done)]
    return exp, done, failed, missing


def read_fit_records(folds) -> pd.DataFrame:
    recs = [pd.read_csv(f"{base(*f)}_fit.csv") for f in folds]
    return pd.concat(recs, ignore_index=True) if recs else pd.DataFrame()


def run_log_times() -> pd.DataFrame:
    """Start and finish of each run script, from run_log.txt."""
    p = OUT / "run_log.txt"
    if not p.exists():
        return pd.DataFrame()
    rows = []
    pat = re.compile(r"^\[(.+?)\] \[pid (\d+)\] ==== (.+?) (started|finished in ([\d.]+) min; (\d+) failed)")
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = pat.match(line)
        if m:
            rows.append({"time": m.group(1), "pid": int(m.group(2)),
                         "what": m.group(3).split(";")[0], "event": m.group(4).split(" ")[0],
                         "minutes": float(m.group(5)) if m.group(5) else np.nan})
    return pd.DataFrame(rows)


def status() -> None:
    """Progress and run times only; reads fit records (times), never a rows or draws file."""
    exp, done, failed, missing = inventory()
    say(f"Stage 2 status {datetime.now():%Y-%m-%d %H:%M}: {len(done)} of {len(exp)} folds "
        f"finished; {len(failed)} recorded failure(s)")
    for f in failed:
        say(f"  FAILED: {f}")
    if done:
        fit = read_fit_records(done)
        g = fit.groupby(["window", "model"])["fold_seconds"]
        tab = pd.DataFrame({"folds": g.size(), "median_s": g.median().round(1),
                            "max_s": g.max().round(1), "total_min": (g.sum() / 60).round(1)})
        say(tab.to_string())
        say(f"Total fold time so far: {fit['fold_seconds'].sum() / 3600:.2f} h")
    left = pd.Series([f"{w} {m}" for (w, m, *_) in missing]).value_counts() if missing else []
    if len(left):
        say("Folds still to run: " + "; ".join(f"{k}: {v}" for k, v in left.items()))


# ======================================================================== loading
def read_gz_csv(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, compression="gzip")


def load_all() -> dict:
    """Rows of every fold, statewide weekly summaries from the draws, fit and k.check records."""
    rows, weekly, fits, kcs = [], [], [], []
    for (win, m, h, sch, y) in expected_folds():
        b = base(win, m, h, sch, y)
        r = read_gz_csv(Path(f"{b}.csv.gz"))
        r["window"], r["model"], r["h"], r["scheme"] = win, m, h, sch
        rows.append(r)
        dr = read_gz_csv(Path(f"{b}_draws.csv.gz")).set_index("week")
        q = np.quantile(dr.to_numpy(float), [0.05, 0.25, 0.75, 0.95], axis=1)
        wk = r.groupby("week").agg(observed=("observed", "sum"), mu=("mu", "sum"))
        wk = wk.reindex(dr.index)
        weekly.append(pd.DataFrame({"window": win, "model": m, "h": h, "scheme": sch,
                                    "season": y, "week": dr.index, "observed": wk["observed"].to_numpy(),
                                    "mu": wk["mu"].to_numpy(), "d05": q[0], "d25": q[1],
                                    "d75": q[2], "d95": q[3], "n_draws": dr.shape[1]}))
        f = pd.read_csv(f"{b}_fit.csv")
        fits.append(f)
        if Path(f"{b}_kcheck.csv").exists():
            kcs.append(pd.read_csv(f"{b}_kcheck.csv"))
    return {"rows": pd.concat(rows, ignore_index=True),
            "weekly": pd.concat(weekly, ignore_index=True),
            "fit": pd.concat(fits, ignore_index=True),
            "kcheck": pd.concat(kcs, ignore_index=True) if kcs else pd.DataFrame()}


# ======================================================================== bootstrap
BOOT = {sch: np.random.default_rng(SEED).integers(0, len(s), size=(N_BOOT, len(s)))
        for sch, s in SCHEMES.items()}


def compare(d: np.ndarray, sch: str, level: float) -> dict:
    """Per-season differences d (seasons in SCHEMES order): mean, percentile interval, t-test."""
    boot = d[BOOT[sch]].mean(axis=1)
    a = 1 - level
    lo, hi = np.quantile(boot, [a / 2, 1 - a / 2])
    t = stats.ttest_1samp(d, 0.0)
    tlo, thi = t.confidence_interval(confidence_level=level)
    return {"level": level, "mean": float(d.mean()), "lo": float(lo), "hi": float(hi),
            "won": int((d > 0).sum()), "n": len(d), "t_lo": float(tlo), "t_hi": float(thi),
            "t_p": float(t.pvalue), "passes": bool(d.mean() > 0 and lo > 0)}


def fmt(r: dict, nd: int = 4) -> str:
    return (f"{r['mean']:+.{nd}f} [{r['lo']:+.{nd}f}, {r['hi']:+.{nd}f}], won {r['won']}/{r['n']}, "
            f"t-test p = {r['t_p']:.2g}")


# ======================================================================== scores
def pit_hist(Fm1: np.ndarray, F: np.ndarray, nb: int = 10) -> np.ndarray:
    """Non-randomized PIT histogram for counts (Czado et al. 2009); density, 1 = calibrated."""
    u = np.linspace(0, 1, nb + 1)
    width = np.maximum(F - Fm1, 1e-300)
    cdf = [np.clip((uj - Fm1) / width, 0, 1).mean() for uj in u]
    return np.diff(cdf) * nb


def rootogram_rule(obs: np.ndarray, exp: np.ndarray) -> list[int]:
    """model_prediction D8: two or more neighbouring counts in 1..20 whose gap
    sqrt(obs) - sqrt(exp) lies beyond +/-1 in the same direction."""
    gap = np.sqrt(obs) - np.sqrt(exp)
    sign = np.where(gap > 1, 1, np.where(gap < -1, -1, 0))
    hits = []
    for k in range(1, 20):
        if sign[k] != 0 and sign[k] == sign[k + 1]:
            hits += [k, k + 1]
    return sorted(set(hits))


def grouped(v: np.ndarray) -> dict:
    v = np.asarray(v, float)
    return {"0": v[0], "1": v[1], "2": v[2], "3-5": v[3:6].sum(), "6-10": v[6:11].sum(),
            ">10": v[11:].sum()}


def season_table(rows: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
    keys = ["window", "model", "h", "scheme", "season"]
    s = rows.groupby(keys).agg(logscore=("logscore", "mean"), crps=("crps", "mean"),
                               n_rows=("logscore", "size")).reset_index()
    w = weekly.assign(abs_err=(weekly["mu"] - weekly["observed"]).abs())
    peak = w.sort_values("week").groupby(keys).apply(
        lambda g: abs(int(g.loc[g["mu"].idxmax(), "week"]) - int(g.loc[g["observed"].idxmax(), "week"])),
        include_groups=False).rename("peak_week_error")
    t = w.groupby(keys).agg(observed_total=("observed", "sum"), forecast_total=("mu", "sum"),
                            statewide_mae=("abs_err", "mean")).join(peak).reset_index()
    return s.merge(t, on=keys)


def pivot(st: pd.DataFrame, win: str, sch: str, col: str) -> dict:
    """{(model, h): array over SCHEMES[sch]}; S is available at every horizon."""
    q = st[(st["window"] == win) & (st["scheme"] == sch)]
    out = {}
    for (m, h), g in q.groupby(["model", "h"]):
        out[(m, h)] = g.set_index("season")[col].reindex(SCHEMES[sch]).to_numpy(float)
    for h in HORIZONS:
        out[("S", h)] = out[("S", 0)]
    return out


# ======================================================================== decision rules
def rules(st: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = []
    for win in WINDOWS:
        for sch in SCHEMES:
            ls = pivot(st, win, sch, "logscore")
            cr = pivot(st, win, sch, "crps")

            def add(rule, a, b, h, level, pf, score="logscore"):
                v = ls if score == "logscore" else cr
                d = v[(a, h)] - v[(b, h)] if score == "logscore" else v[(b, h)] - v[(a, h)]
                r = compare(d, sch, level)
                out.append({"window": win, "scheme": sch, "rule": rule, "score": score,
                            "model": a, "reference": b, "h": h, **r,
                            "pass_fail_applies": pf})
            for h in HORIZONS:
                for m in MAIN:
                    add("R1", m, "S", h, LEVEL["R1"], True)
                    add("R1 (CRPS, reported)", m, "S", h, LEVEL["R1"], False, "crps")
                for m in SECONDARY:
                    add("vs S (reported)", m, "S", h, LEVEL["R1"], False)
                for i, a in enumerate(MAIN):
                    for b in MAIN[i + 1:]:
                        add("R2", a, b, h, LEVEL["R2"], h == 4)
                for mw, m in WEATHER.items():
                    add("R3", mw, m, h, LEVEL["R3"], h == 4)
            add("E3 vs E (reported)", "E3", "E", 4, LEVEL["R1"], False)
    res = pd.DataFrame(out)
    res["passes"] = res["passes"].astype(object)
    res.loc[~res["pass_fail_applies"], "passes"] = np.nan
    # R2 reads both ways: "a beats b" if a - b passes, "b beats a" if the interval is below 0.
    r2 = res["rule"] == "R2"
    res.loc[r2, "r2_result"] = np.where(
        res.loc[r2, "passes"] == True, res.loc[r2, "model"] + " beats " + res.loc[r2, "reference"],  # noqa: E712
        np.where(res.loc[r2, "hi"] < 0, res.loc[r2, "reference"] + " beats " + res.loc[r2, "model"],
                 "no clear difference"))
    res.loc[r2 & ~res["pass_fail_applies"], "r2_result"] = "(h = 1, 2: reported only)"
    r4 = []
    for win in WINDOWS:
        for sch in SCHEMES:
            r4.append({"window": win, "scheme": sch, **r4_rule(pivot(st, win, sch, "logscore"), sch),
                       "decides": win == "w22_44" and sch == "loso"})
    return res, pd.DataFrame(r4)


def r4_rule(ls: dict, sch: str) -> dict:
    """R4 cascade (STAGE1_PROPOSAL.md section 6): best at h = 4 and all tied with it (99.17%
    interval for model - best includes 0); among those the best at h = 2 and all tied; then
    h = 1; then the simplest in the order G < H < L < E."""
    kept = list(MAIN)
    trail = []
    for h in (4, 2, 1):
        best = max(kept, key=lambda m: ls[(m, h)].mean())
        tied = [best]
        for m in kept:
            if m != best:
                r = compare(ls[(m, h)] - ls[(best, h)], sch, LEVEL["R4"])
                if r["lo"] <= 0 <= r["hi"]:
                    tied.append(m)
        kept = [m for m in kept if m in tied]
        trail.append(f"h={h}: best {best}; kept {', '.join(sorted(kept, key=SIMPLICITY.index))}")
    final = sorted(kept, key=SIMPLICITY.index)[0]
    return {"final_model": final, "kept_after_cascade": ",".join(sorted(kept, key=SIMPLICITY.index)),
            "steps": " | ".join(trail)}


def r5(st: pd.DataFrame, weekly: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """Season size (correlation of log totals across seasons, 95% season bootstrap) and
    coverage (statewide from the draws; county-week from the rows' quantiles)."""
    out = []
    for (win, sch, m, h), g in st.groupby(["window", "scheme", "model", "h"]):
        g = g.set_index("season").reindex(SCHEMES[sch])
        lo_, lf = np.log(g["observed_total"].to_numpy(float)), np.log(g["forecast_total"].to_numpy(float))
        r = float(np.corrcoef(lo_, lf)[0, 1])
        bs = []
        for idx in BOOT[sch]:
            a, b = lo_[idx], lf[idx]
            bs.append(np.corrcoef(a, b)[0, 1] if a.std() > 0 and b.std() > 0 else np.nan)
        bs = np.array(bs)
        lo, hi = np.nanquantile(bs, [0.025, 0.975])
        factor = np.exp(np.abs(lo_ - lf))
        w = weekly[(weekly["window"] == win) & (weekly["scheme"] == sch) &
                   (weekly["model"] == m) & (weekly["h"] == h)]
        cov90 = float(((w["observed"] >= w["d05"]) & (w["observed"] <= w["d95"])).mean())
        cov50 = float(((w["observed"] >= w["d25"]) & (w["observed"] <= w["d75"])).mean())
        rr = rows[(rows["window"] == win) & (rows["scheme"] == sch) & (rows["model"] == m) &
                  (rows["h"] == h)]
        cw90 = float(((rr["observed"] >= rr["q05"]) & (rr["observed"] <= rr["q95"])).mean())
        cw50 = float(((rr["observed"] >= rr["q25"]) & (rr["observed"] <= rr["q75"])).mean())
        tracks = bool(r > 0 and lo > 0)
        coverage_ok = bool(0.85 <= cov90 <= 0.95 and 0.40 <= cov50 <= 0.60)
        rec = {"window": win, "scheme": sch, "model": m, "h": h, "season_total_corr": r,
               "corr_lo": float(lo), "corr_hi": float(hi), "boot_nan": int(np.isnan(bs).sum()),
               "tracks_season_size": tracks, "factor_off_median": float(np.median(factor)),
               "factor_off_max": float(factor.max()),
               "statewide_cov90": cov90, "statewide_cov50": cov50, "coverage_ok": coverage_ok,
               "countyweek_cov90": cw90, "countyweek_cov50": cw50,
               "countyweek_band_ok": bool(0.85 <= cw90 <= 0.95 and 0.40 <= cw50 <= 0.60),
               "passes_both": tracks and coverage_ok}
        for y in LAST_SEASONS_MISSED:
            if y in g.index:
                rec[f"obs_over_forecast_{y}"] = float(g.loc[y, "observed_total"] / g.loc[y, "forecast_total"])
        out.append(rec)
    return pd.DataFrame(out)


# ======================================================================== checks
def checks(D: dict, st: pd.DataFrame) -> dict:
    fit, rows, kc = D["fit"], D["rows"], D["kcheck"]
    C = {}
    # C1
    c1 = []
    for (win, m), g in fit.groupby(["window", "model"]):
        rec = {"window": win, "model": m, "folds": len(g)}
        if g["converged"].notna().any():          # E, E3 fit nothing: no convergence record
            rec["converged"] = int((g["converged"] == True).sum())  # noqa: E712
        if g["n_warnings"].notna().any():
            rec["folds_with_warnings"] = int((g["n_warnings"] > 0).sum())
        if g["rounds"].notna().any():             # L, L+W: C1 = rounds below the 2,000 cap
            rec.update(rounds_min=int(g["rounds"].min()), rounds_median=float(g["rounds"].median()),
                       rounds_max=int(g["rounds"].max()))
        if g["min_eigen_fisher"].notna().any():   # H, H+W: Fisher information positive definite
            rec["min_eigen_fisher_min"] = float(g["min_eigen_fisher"].min())
        c1.append(rec)
    C["c1"] = pd.DataFrame(c1)
    # C2
    gam = fit[fit["model"].isin(["S", "G", "GW"])]
    c2 = []
    for (win, m), g in gam.groupby(["window", "model"]):
        dbl = g[g["c2"] != "none"]
        terms, still = {}, {}
        for a in dbl["c2"]:
            first, _, rest = a.partition("|")
            for t in first.replace("doubled:", "").split(";"):
                terms[t.strip()] = terms.get(t.strip(), 0) + 1
            for t in rest.replace("still flagged:", "").split(";"):
                if t.strip():
                    still[t.strip()] = still.get(t.strip(), 0) + 1
        c2.append({"window": win, "model": m, "fits": len(g), "fits_with_doubling": len(dbl),
                   "terms_doubled": "; ".join(f"{k} ({v})" for k, v in sorted(terms.items())),
                   "still_flagged": "; ".join(f"{k} ({v})" for k, v in sorted(still.items()))})
    C["c2"] = pd.DataFrame(c2)
    # C3: main models at h = 4, pooled over each scheme's held-out folds
    c3, root = [], []
    for win in WINDOWS:
        for sch in SCHEMES:
            for m in MAIN:
                p = rows[(rows["window"] == win) & (rows["scheme"] == sch) & (rows["model"] == m) &
                         (rows["h"] == 4)]
                y = p["observed"].to_numpy(int)
                kmax = max(int(y.max()), 21)
                obs = np.bincount(y, minlength=kmax + 1).astype(float)
                if p["theta"].isna().any():          # H as a path mixture (before D14)
                    if not (OUT / "c3_H_expected.csv").exists():
                        stop("C3 for H (path mixture) needs outputs/stage2/c3_H_expected.csv.",
                             ["run src/stage2_c3_hhh4.R"])
                    hexp = pd.read_csv(OUT / "c3_H_expected.csv")
                    q = hexp[(hexp["window"] == win) & (hexp["scheme"] == sch)]
                    e = q[q["count"] >= 0].groupby("count")["expected"].sum()
                    e = e.reindex(range(kmax + 1), fill_value=0.0).to_numpy(float).copy()
                else:
                    th, mu = p["theta"].to_numpy(float), p["mu"].to_numpy(float)
                    e = np.array([stats.nbinom.pmf(k, th, th / (th + mu)).sum() for k in range(kmax + 1)])
                e[-1] += len(y) - e.sum()            # the tail beyond kmax joins the last bin
                hits = rootogram_rule(obs, e)
                zo, ze = obs[0] / len(y), e[0] / len(y)
                c3.append({"window": win, "scheme": sch, "model": m,
                           "observed_zero_share": zo, "expected_zero_share": ze,
                           "zero_diff_pp": 100 * (zo - ze), "zero_flag": abs(zo - ze) > 0.02,
                           "rootogram_flag": bool(hits), "rootogram_counts": str(hits),
                           **{f"obs_{k}": v for k, v in grouped(obs).items()},
                           **{f"exp_{k}": v for k, v in grouped(e).items()}})
                root += [{"window": win, "scheme": sch, "model": m, "count": k, "observed": obs[k],
                          "expected": e[k]} for k in range(kmax + 1)]
    C["c3"], C["c3_root"] = pd.DataFrame(c3), pd.DataFrame(root)
    # C4: PIT, every model x horizon (coverage is in R5)
    pit = []
    for (win, sch, m, h), g in rows.groupby(["window", "scheme", "model", "h"]):
        dens = pit_hist(g["F_ym1"].to_numpy(float), g["F_y"].to_numpy(float))
        pit += [{"window": win, "scheme": sch, "model": m, "h": h, "bin": i + 1, "density": v}
                for i, v in enumerate(dens)]
    C["c4_pit"] = pd.DataFrame(pit)
    # C5: randomized quantile residuals, top 11 counties, lags 1-4 within county-season
    rng = np.random.default_rng(SEED)
    s0 = rows[(rows["model"] == "S") & (rows["scheme"] == "loso") & (rows["window"] == "w22_44")]
    top = s0.groupby("county")["observed"].sum().sort_values(ascending=False).index[:TOP11_N].tolist()
    c5 = []
    for (win, sch, m, h), g in rows[rows["county"].isin(top)].groupby(["window", "scheme", "model", "h"]):
        g = g.sort_values(["county", "season", "week"])
        u = g["F_ym1"].to_numpy(float) + rng.uniform(size=len(g)) * (g["F_y"] - g["F_ym1"]).to_numpy(float)
        r = stats.norm.ppf(np.clip(u, 1e-12, 1 - 1e-12))
        grp = (g["county"] + "_" + g["season"].astype(str)).to_numpy()
        wk = g["week"].to_numpy()
        rec = {"window": win, "scheme": sch, "model": m, "h": h}
        for k in range(1, 5):
            ok = (grp[k:] == grp[:-k]) & (wk[k:] - wk[:-k] == k)
            rec[f"lag{k}"] = float(np.corrcoef(r[k:][ok], r[:-k][ok])[0, 1])
        rec["lag_h"] = rec.get(f"lag{h}", np.nan) if h in (1, 2, 4) else np.nan
        rec["lag_h_over_0.2"] = bool(rec["lag_h"] > 0.2) if h else np.nan
        c5.append(rec)
    C["c5"], C["c5_counties"] = pd.DataFrame(c5), top
    # C6: L's theta out of fold vs in sample
    lf = fit[fit["model"].isin(["L", "LW"])].copy()
    lf["ratio_in_over_oof"] = lf["theta_in_sample"] / lf["theta"]
    C["c6"] = lf.groupby(["window", "model", "h"]).agg(
        theta_oof_median=("theta", "median"), theta_in_median=("theta_in_sample", "median"),
        ratio_median=("ratio_in_over_oof", "median"), ratio_min=("ratio_in_over_oof", "min"),
        ratio_max=("ratio_in_over_oof", "max")).reset_index()
    # C7: drift, observed / forecast season totals vs year, each model at h = 4 (and S)
    c7 = []
    for (win, sch, m, h), g in st[st["h"].isin([0, 4])].groupby(["window", "scheme", "model", "h"]):
        ratio = g["observed_total"] / g["forecast_total"]
        rho, p = stats.spearmanr(g["season"], ratio)
        c7.append({"window": win, "scheme": sch, "model": m, "h": h, "spearman_rho": rho,
                   "p": p, "ratio_min": ratio.min(), "ratio_max": ratio.max()})
    C["c7"] = pd.DataFrame(c7)
    # C8, C9: hhh4 fit records
    hf = fit[fit["model"].isin(["H", "HW"])]
    C["c8"] = hf.groupby(["window", "model", "h"]).agg(
        rho_peak_median=("c8_rho_peak", "median"), rho_peak_max=("c8_rho_peak", "max"),
        rho_max_max=("c8_rho_max", "max"), max_simulated=("c8_max_sim", "max"),
        folds_flagged_over_400=("c8_flag", lambda s: int((s == True).sum()))).reset_index()
    h2 = hf[hf["h"] > 1]
    C["c9"] = h2.groupby(["window", "model", "h"]).agg(
        c9_max=("c9_diff", "max"), c9_median=("c9_diff", "median"),
        reruns_5000=("nsim_scores", lambda s: int((s == 5000).sum()))).reset_index()
    return C


# ======================================================================== integrity
def integrity(rows: pd.DataFrame) -> list[str]:
    msgs = []
    n = rows.groupby(["window", "model", "h", "scheme", "season"]).size()
    for win, (a, b) in WINDOWS.items():
        want = 58 * (b - a + 1)
        got = n.xs(win, level="window")
        if not (got == want).all():
            raise SystemExit(f"{win}: folds with a row count other than {want}")
        msgs.append(f"{win}: every fold has {want} county-weeks")
    key = ["window", "scheme", "season", "county", "week"]
    nobs = rows.groupby(key)["observed"].nunique()
    if (nobs != 1).any():
        raise SystemExit("observed counts differ between models for the same county-week")
    msgs.append("observed counts identical across all models and horizons for each county-week")
    nb = rows[rows["theta"].notna()]
    ls = stats.nbinom.logpmf(nb["observed"], nb["theta"], nb["theta"] / (nb["theta"] + nb["mu"]))
    dmax = float(np.max(np.abs(ls - nb["logscore"])))
    if dmax > 1e-8:
        raise SystemExit(f"NB log scores recomputed in Python differ from R by {dmax:.2e}")
    msgs.append(f"NB log scores recomputed with scipy: max abs difference from R {dmax:.1e} "
                f"({len(nb):,} county-weeks; any H path-mixture rows are exact mixtures, checked in R)")
    return msgs


def s_reproducibility(rows: pd.DataFrame) -> str:
    """S leave-one-season-out, weeks 22-44, vs model_prediction's saved S folds (§3.2)."""
    mp = MF.parent / "model_prediction" / "outputs" / "folds"
    s = rows[(rows["model"] == "S") & (rows["scheme"] == "loso") & (rows["window"] == "w22_44")]
    diffs, lsd, n = [], [], 0
    for y in SCHEMES["loso"]:
        f = mp / f"S_{y}.csv"
        if not f.exists():
            continue
        o = pd.read_csv(f)[["county", "week", "mu", "logscore"]]
        m = s[s["season"] == y].merge(o, on=["county", "week"], suffixes=("", "_mp"))
        if len(m) != (s["season"] == y).sum() or len(m) != len(o):
            return f"season {y}: rows do not match model_prediction's S fold (check not possible)"
        diffs.append(np.max(np.abs(m["mu"] / m["mu_mp"] - 1)))
        lsd.append(abs(m["logscore"].mean() - m["logscore_mp"].mean()))
        n += 1
    if not n:
        return "model_prediction S folds not found; reproducibility check not run"
    return (f"{n} seasons compared: largest relative difference in a forecast mean "
            f"{max(diffs):.1e}; largest difference in a season's mean log score {max(lsd):.1e}")


# ======================================================================== charts
def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_gains(res: pd.DataFrame, win: str, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, facecolor=SURF)
    for ax, sch in zip(axes, SCHEMES):
        q = res[(res["rule"] == "R1") & (res["window"] == win) & (res["scheme"] == sch)]
        for j, m in enumerate(MAIN):
            g = q[q["model"] == m].set_index("h").reindex(HORIZONS)
            x = np.arange(3) + (j - 1.5) * 0.17
            ax.vlines(x, g["lo"], g["hi"], color=COLOR[m], linewidth=2)
            ax.plot(x, g["mean"], "o", color=COLOR[m], markersize=8, markeredgecolor=SURF,
                    markeredgewidth=1.5, label=m)
        ax.axhline(0, color=INK2, linewidth=1)
        ax.text(2.45, 0, " S", color=INK2, fontsize=9, va="center")
        style(ax)
        ax.set_xticks(range(3), [f"h = {h}" for h in HORIZONS])
        ax.set_title(SCHEME_LABEL[sch], color=INK, fontsize=10, loc="left")
    axes[0].set_ylabel("log-score gain over S per county-week", color=INK2)
    axes[0].legend(frameon=False, fontsize=9, labelcolor=INK2, ncol=4, loc="upper left")
    fig.suptitle(f"R1: gain over S with 95% season-bootstrap intervals, {WIN_LABEL[win]}",
                 color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURF)
    plt.close(fig)


def chart_pit(pit: pd.DataFrame, win: str, path: Path) -> None:
    ms = ["S"] + MAIN
    fig, axes = plt.subplots(1, len(ms), figsize=(13, 2.8), sharey=True, facecolor=SURF)
    for ax, m in zip(axes, ms):
        h = 0 if m == "S" else 4
        q = pit[(pit["window"] == win) & (pit["scheme"] == "loso") & (pit["model"] == m) & (pit["h"] == h)]
        ax.bar(np.arange(10) / 10 + 0.05, q["density"], width=0.096,
               color=COLOR.get(m, INK2), edgecolor=SURF)
        ax.axhline(1, color=INK, linewidth=1.2, linestyle="--")
        style(ax)
        ax.set_title(m if m == "S" else f"{m}, h = 4", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("PIT value", color=INK2)
    axes[0].set_ylabel("density (1 = calibrated)", color=INK2)
    fig.suptitle(f"C4: PIT histograms, leave one season out, {WIN_LABEL[win]}. U-shape = "
                 "over-confident; hump = under-confident", color=INK, fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURF)
    plt.close(fig)


def chart_totals(st: pd.DataFrame, win: str, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, facecolor=SURF)
    for ax, sch in zip(axes, SCHEMES):
        q = st[(st["window"] == win) & (st["scheme"] == sch)]
        obs = q[q["model"] == "S"].set_index("season")["observed_total"]
        ax.plot(obs.index, obs.values, color=INK, linewidth=2, marker="o", markersize=5, label="observed")
        for m in MAIN:
            g = q[(q["model"] == m) & (q["h"] == 4)].set_index("season")["forecast_total"]
            ax.plot(g.index, g.values, color=COLOR[m], linewidth=2, label=f"{m}, h = 4")
        g = q[q["model"] == "S"].set_index("season")["forecast_total"]
        ax.plot(g.index, g.values, color=INK2, linewidth=1.5, linestyle="--", label="S")
        ax.set_yscale("log")
        style(ax)
        ax.set_title(SCHEME_LABEL[sch], color=INK, fontsize=10, loc="left")
    axes[0].set_ylabel("statewide season total (log scale)", color=INK2)
    axes[0].legend(frameon=False, fontsize=8, labelcolor=INK2, ncol=2)
    fig.suptitle(f"Season totals: observed and summed forecast means, {WIN_LABEL[win]}",
                 color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURF)
    plt.close(fig)


# ======================================================================== report
def md_table(df: pd.DataFrame, floatfmt: str = "{:.4f}") -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if np.isnan(v) else floatfmt.format(v))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def interval(r) -> str:
    return f"{r['mean']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}]"


def verdict(p) -> str:
    return "" if pd.isna(p) else ("**passes**" if p else "does not pass")


def write_report(res, r4t, r5t, st, C, integ, srep, times, fit) -> None:
    prim = res[(res["window"] == "w22_44") & (res["scheme"] == "loso")]
    r1 = prim[prim["rule"] == "R1"]
    r4p = r4t[r4t["decides"]].iloc[0]
    r5p = r5t[(r5t["window"] == "w22_44") & (r5t["scheme"] == "loso")]
    L = []
    L.append("# Stage 2 report: forecasting weekly county WNV cases (model_forecast)\n")
    L.append(f"Written by `src/stage2_summarize.py` on {datetime.now():%Y-%m-%d %H:%M}. "
             "**Stage 2 stops here for the plan author's review** (ANALYSIS_PLAN.md §7). "
             "Methods: the frozen plan, STAGE1_PROPOSAL.md §5-§7, DEVIATIONS.md.\n")
    L.append("## Plain-language summary\n")
    L.append("Primary analysis: leave one season out, weeks 22-44, main score the log score "
             "(how much probability the forecast gave to what happened; higher is better). "
             "A gain of 0.05 means about 5% more probability per county-week than S.\n")
    beats = {h: [m for m in MAIN if r1[(r1["model"] == m) & (r1["h"] == h)]["passes"].iloc[0]]
             for h in HORIZONS}
    L.append("1. **Better than the season-only model S?** " + "; ".join(
        f"h = {h}: {', '.join(beats[h]) if beats[h] else 'none'} beat S" for h in HORIZONS) +
        " (rule R1, 95% interval entirely above 0).")
    r2 = prim[(prim["rule"] == "R2") & (prim["h"] == 4)]
    clear = [x for x in r2["r2_result"] if "beats" in x]
    rank = sorted(MAIN, key=lambda m: -r1[(r1["model"] == m) & (r1["h"] == 4)]["mean"].iloc[0])
    L.append(f"2. **Which model is best?** At h = 4 the ranking by mean log score is "
             f"{' > '.join(rank)}. Clear pairwise differences (R2, 99.17%): "
             f"{'; '.join(clear) if clear else 'none'}. The final-model rule R4 picks "
             f"**{r4p['final_model']}** ({r4p['steps']}).")
    r3 = prim[(prim["rule"] == "R3") & (prim["h"] == 4)]
    w_add = [f"{LABEL[m]}" for m, p in zip(r3["model"], r3["passes"]) if p]
    L.append(f"3. **Does weather add anything once recent cases are in?** "
             f"{'Yes for ' + ', '.join(w_add) if w_add else 'No'}: R3 at h = 4 (98.3%) "
             + "; ".join(f"{LABEL[m]} vs {LABEL[WEATHER[m]]} {interval(r)}" for m, r in
                         zip(r3["model"], r3.to_dict('records'))) + ".")
    q4 = r5p[(r5p["model"].isin(MAIN)) & (r5p["h"] == 4)]
    yes = q4[q4["passes_both"]]["model"].tolist()
    L.append(f"4. **Season size and statewide coverage?** "
             f"{'Yes for ' + ', '.join(yes) if yes else 'No main model passes both parts'} "
             "(R5 at h = 4). Season-total correlation: " +
             "; ".join(f"{r.model} {r.season_total_corr:+.2f} [{r.corr_lo:+.2f}, {r.corr_hi:+.2f}]"
                       for r in q4.itertuples()) + ". Statewide 90% / 50% coverage: " +
             "; ".join(f"{r.model} {100 * r.statewide_cov90:.0f}% / {100 * r.statewide_cov50:.0f}%"
                       for r in q4.itertuples()) + ".\n")
    L.append("Forward-in-time results and the weeks 22-51 window are in the sections below, in "
             "the same form. Limitations that apply to every result: counts are final, not as "
             "known at the time (most flattering at h = 1); L's statewide bands carry no "
             "parameter uncertainty; 2026 is not used here.\n")

    for win in WINDOWS:
        for sch in SCHEMES:
            q = res[(res["window"] == win) & (res["scheme"] == sch)]
            L.append(f"## {WIN_LABEL[win]}, {SCHEME_LABEL[sch]}\n")
            means = st[(st["window"] == win) & (st["scheme"] == sch)].groupby(["model", "h"])[
                ["logscore", "crps", "statewide_mae", "peak_week_error"]].mean().reset_index()
            L.append("**Mean scores over seasons** (log score: higher is better; CRPS, statewide "
                     "weekly MAE and peak-week error: lower is better)\n")
            L.append(md_table(means))
            L.append("")
            for rule, title in (("R1", "R1: each main model vs S (95%)"),
                                ("R2", "R2: pairs of main models (99.17%; pass/fail at h = 4 only)"),
                                ("R3", "R3: weather vs no weather (98.3%; pass/fail at h = 4 only)"),
                                ("vs S (reported)", "Secondary models vs S (95%, reported)"),
                                ("R1 (CRPS, reported)", "CRPS gain over S (95%, reported; positive = better)")):
                cols = ["model", "reference", "h", "mean", "lo", "hi", "won", "n", "t_p", "passes"]
                t = q[q["rule"] == rule][cols + (["r2_result"] if rule == "R2" else [])].copy()
                t["passes"] = t["passes"].map(verdict)
                L.append(f"**{title}**\n")
                L.append(md_table(t))
                L.append("")
            r4r = r4t[(r4t["window"] == win) & (r4t["scheme"] == sch)].iloc[0]
            L.append(f"**R4 (final-model rule{'; this one decides' if r4r['decides'] else '; reported only'}):** "
                     f"{r4r['final_model']} — {r4r['steps']}\n")
            t = r5t[(r5t["window"] == win) & (r5t["scheme"] == sch)].drop(columns=["window", "scheme"])
            L.append("**R5: season size and coverage** (tracks = correlation > 0 with 95% interval "
                     "above 0; coverage_ok = statewide 90% in 85-95% and 50% in 40-60%)\n")
            L.append(md_table(t, "{:.3f}"))
            L.append("")

    L.append("## Checks C1-C9\n")
    L.append("**Integrity.** " + " ".join(m + "." for m in integ) +
             f" S reproducibility vs model_prediction (§3.2): {srep}.\n")
    L.append("**C1 convergence.** No fold failed (the summary does not run otherwise).\n")
    L.append(md_table(C["c1"], "{:.3g}"))
    L.append("\n**C2 basis size** (terms doubled once; still flagged after doubling are reported)\n")
    L.append(md_table(C["c2"]))
    L.append("\n**C3 count distribution, main models at h = 4** (flags: zeros off by > 2 "
             "percentage points; model_prediction D8 rootogram rule)\n")
    L.append(md_table(C["c3"][["window", "scheme", "model", "observed_zero_share",
                               "expected_zero_share", "zero_flag", "rootogram_flag",
                               "rootogram_counts"]], "{:.4f}"))
    L.append("\n**C4 PIT and coverage**: PIT densities by bin in `c4_pit.csv`; coverage in R5 above. "
             "County-week 90% coverage is naturally high when most forecasts put 90%+ on zero, so "
             "the PIT histogram is the better county-week check.\n")
    L.append(f"**C5 leftover autocorrelation** of randomized quantile residuals, top 11 counties "
             f"({', '.join(C['c5_counties'])}); lag-h value > 0.2 is a limitation\n")
    L.append(md_table(C["c5"], "{:.3f}"))
    L.append("\n**C6 L's dispersion**: θ in sample ÷ θ out of fold (> 1: in-sample means would "
             "have made L over-confident)\n")
    L.append(md_table(C["c6"], "{:.3f}"))
    L.append("\n**C7 drift**: Spearman ρ of observed ÷ forecast season totals against year\n")
    L.append(md_table(C["c7"], "{:.3f}"))
    L.append("\n**C8 hhh4 stability** (largest simulated county-week must stay ≤ 400)\n")
    L.append(md_table(C["c8"], "{:.3f}"))
    L.append("\n**C9 Monte Carlo error** (log score of path halves; > 0.001 reruns with 5,000 paths)\n")
    L.append(md_table(C["c9"], "{:.5f}"))
    L.append("\n## Run times\n")
    tt = fit.groupby(["window", "model"])["fold_seconds"].agg(["size", "median", "max", "sum"])
    tt["sum"] = tt["sum"] / 60
    tt = tt.rename(columns={"size": "folds", "median": "median_s", "max": "max_s",
                            "sum": "total_min"}).reset_index()
    L.append(md_table(tt, "{:.1f}"))
    L.append(f"\nTotal fold time {fit['fold_seconds'].sum() / 3600:.1f} h.")
    if len(times):
        L.append("\nRun scripts (from run_log.txt):\n")
        L.append(md_table(times, "{:.1f}"))
    L.append("\n## Files\n")
    L.append("`season_scores.csv` (one row per window × scheme × model × horizon × season), "
             "`comparisons.csv` (every R1-R3 and reported comparison), `r4_final_model.csv`, "
             "`r5_season_size_coverage.csv`, `c1_*.csv` to `c9_*.csv`, `stage2_results_log.txt`, "
             "charts `fig_r1_gains_<window>.png`, `fig_pit_<window>.png`, `fig_season_totals_<window>.png`.")
    (OUT / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ======================================================================== main
def stop(msg: str, lines: list[str]) -> None:
    text = ["# Stage 2 report: STOPPED before any result", "",
            f"Written by `src/stage2_summarize.py` on {datetime.now():%Y-%m-%d %H:%M}.", "",
            msg, "", *[f"- {x}" for x in lines], "",
            "No score was computed. Per STAGE1_PROPOSAL.md §7 and ground rule 6, the plan author "
            "decides what happens next."]
    (OUT / "REPORT.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))
    sys.exit(2)


def main() -> None:
    if "--status" in sys.argv:
        status()
        return
    exp, done, failed, missing = inventory()
    if failed:
        stop(f"{len(failed)} fold(s) recorded a C1/C8 failure:", failed)
    if missing:
        stop(f"{len(missing)} of {len(exp)} folds are not finished; run the Stage 2 run scripts "
             "first (they resume).", [" ".join(map(str, f)) for f in missing[:50]] +
             (["..."] if len(missing) > 50 else []))

    say("Stage 2 results log (written by src/stage2_summarize.py)")
    say("=" * 78)
    D = load_all()
    say(f"Folds loaded: {len(exp)}; county-week rows: {len(D['rows']):,}")
    integ = integrity(D["rows"])
    for m in integ:
        say("  " + m)
    srep = s_reproducibility(D["rows"])
    say("S reproducibility vs model_prediction: " + srep)

    st = season_table(D["rows"], D["weekly"])
    st.to_csv(OUT / "season_scores.csv", index=False)
    res, r4t = rules(st)
    res.to_csv(OUT / "comparisons.csv", index=False)
    r4t.to_csv(OUT / "r4_final_model.csv", index=False)
    r5t = r5(st, D["weekly"], D["rows"])
    r5t.to_csv(OUT / "r5_season_size_coverage.csv", index=False)
    for (win, sch), q in res.groupby(["window", "scheme"], sort=False):
        say(f"\n== {WIN_LABEL[win]}, {SCHEME_LABEL[sch]} ==")
        for r in q[q["rule"].isin(["R1", "R2", "R3"])].to_dict("records"):
            say(f"  {r['rule']} h={r['h']} {LABEL[r['model']]} vs {LABEL[r['reference']]}: {fmt(r)}"
                f"{'' if pd.isna(r['passes']) else ' -> ' + ('PASSES' if r['passes'] else 'does not pass')}")
        r4r = r4t[(r4t["window"] == win) & (r4t["scheme"] == sch)].iloc[0]
        say(f"  R4: {r4r['final_model']} ({r4r['steps']}){' <- DECIDES' if r4r['decides'] else ''}")

    C = checks(D, st)
    names = {"c1": "convergence", "c2": "basis_size", "c3": "count_distribution",
             "c5": "autocorrelation", "c6": "lgb_dispersion", "c7": "drift",
             "c8": "hhh4_stability", "c9": "monte_carlo"}
    for k, nm in names.items():
        C[k].to_csv(OUT / f"{k}_{nm}.csv", index=False)
    C["c3_root"].to_csv(OUT / "c3_rootogram.csv", index=False)
    C["c4_pit"].to_csv(OUT / "c4_pit.csv", index=False)
    D["fit"].to_csv(OUT / "fit_records_all_folds.csv", index=False)
    if len(D["kcheck"]):
        D["kcheck"].to_csv(OUT / "c2_kcheck_all_folds.csv", index=False)
    for win in WINDOWS:
        chart_gains(res, win, OUT / f"fig_r1_gains_{win}.png")
        chart_pit(C["c4_pit"], win, OUT / f"fig_pit_{win}.png")
        chart_totals(st, win, OUT / f"fig_season_totals_{win}.png")
    times = run_log_times()
    write_report(res, r4t, r5t, st, C, integ, srep, times, D["fit"])
    (OUT / "stage2_results_log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT / 'REPORT.md'}")


if __name__ == "__main__":
    main()
