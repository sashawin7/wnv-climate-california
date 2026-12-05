"""Stage 2 scoring, uncertainty, decision rules and held-out assumption checks.

Reads the held-out predictions in outputs/folds/ (written by stage2_fit_folds.R) and the
full-fit check tables in outputs/stage2/ (written by stage2_full_fit_checks.R), and writes
tables, diagnostic charts and a results log to outputs/stage2/.

Methods are exactly those of STAGE1_PROPOSAL.md (approved 2026-11-13) sections 4-6, with
the details fixed before results in DEVIATIONS.md D7-D11:
  - main score: log score, averaged over a season's 1,334 county-weeks, then over seasons
  - uncertainty: bootstrap over the 20 seasons (10,000 resamples, seed 20261113)
  - R1: SW vs S, 95% interval entirely above zero
  - R2: SW vs SW-without-X, 98.3% interval (Bonferroni 5%/3) entirely above zero
  - R3: W vs S, 95% interval and seasons won, no pass/fail
  - secondary scores (CRPS, statewide errors and coverage, season totals, peak week)
  - checks: C1, C2 (from fit records), C3 (held-out part + full part), C4, C5 and C6 (read
    from the full-fit tables), C7

Usage: python src/stage2_summarize.py
"""
from __future__ import annotations

import os
from pathlib import Path

# keep matplotlib's font cache inside model_prediction/ (must be set before import)
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent.parent / ".cache" / "mpl"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

MP = Path(__file__).resolve().parent.parent
FOLDS = MP / "outputs" / "folds"
OUT = MP / "outputs" / "stage2"
SEED = 20261113
N_BOOT = 10_000
SEASONS = list(range(2006, 2026))
MAIN = ["S", "W", "SW", "SW_noT", "SW_noH", "SW_noP"]
S2 = ["S2_S", "S2_SW"]
LABEL = {"S": "S", "W": "W", "SW": "SW", "SW_noT": "SW without temperature",
         "SW_noH": "SW without humidity", "SW_noP": "SW without precipitation",
         "S2_S": "S2: S with county-specific timing",
         "S2_SW": "S2: SW with county-specific timing"}

# chart tokens (dataviz reference palette, light mode)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
C1_, C2_ = "#2a78d6", "#eb6834"

LOG: list[str] = []


def say(s: str = "") -> None:
    print(s)
    LOG.append(s)


# ---------------------------------------------------------------- loading
def fold_complete(model: str, season: int) -> bool:
    b = FOLDS / f"{model}_{season}"
    return all(Path(f"{b}{s}").exists()
               for s in (".csv", "_statewide_draws.csv", "_fit.csv", "_kcheck.csv"))


def load_models(models: list[str], require: bool) -> dict:
    preds, fits, kcs, draws = [], [], [], {}
    for m in models:
        for y in SEASONS:
            if not fold_complete(m, y):
                if require:
                    raise SystemExit(f"missing fold: {m} {y}")
                continue
            b = FOLDS / f"{m}_{y}"
            p = pd.read_csv(f"{b}.csv")
            p["model"] = m
            preds.append(p)
            fits.append(pd.read_csv(f"{b}_fit.csv"))
            kcs.append(pd.read_csv(f"{b}_kcheck.csv"))
            draws[(m, y)] = pd.read_csv(f"{b}_statewide_draws.csv").set_index("week")
    if not preds:
        return {}
    return {"pred": pd.concat(preds, ignore_index=True),
            "fit": pd.concat(fits, ignore_index=True),
            "kcheck": pd.concat(kcs, ignore_index=True), "draws": draws}


# ---------------------------------------------------------------- bootstrap
BOOT_IDX = np.random.default_rng(SEED).integers(0, len(SEASONS), size=(N_BOOT, len(SEASONS)))


def compare(season_scores: pd.DataFrame, a: str, b: str, level: float,
            higher_better: bool = True) -> dict:
    """Gain of model a over model b, per season, with bootstrap and t intervals."""
    sa = season_scores[a].reindex(SEASONS).to_numpy()
    sb = season_scores[b].reindex(SEASONS).to_numpy()
    d = sa - sb if higher_better else sb - sa
    boot = d[BOOT_IDX].mean(axis=1)
    alpha = 1 - level
    lo, hi = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    t = stats.ttest_1samp(d, 0.0)
    tlo, thi = t.confidence_interval(confidence_level=level)
    return {"model": a, "reference": b, "interval_level": level, "mean_gain": d.mean(),
            "boot_lo": lo, "boot_hi": hi, "seasons_won": int((d > 0).sum()),
            "n_seasons": len(d), "t_lo": tlo, "t_hi": thi, "t_pvalue": t.pvalue,
            "exp_gain": float(np.exp(d.mean())) if higher_better else np.nan}


def fmt_cmp(r: dict) -> str:
    return (f"{LABEL[r['model']]} vs {LABEL[r['reference']]}: mean gain {r['mean_gain']:+.4f} "
            f"[{100 * r['interval_level']:.1f}% bootstrap {r['boot_lo']:+.4f}, {r['boot_hi']:+.4f}]"
            f"; t-interval [{r['t_lo']:+.4f}, {r['t_hi']:+.4f}], p = {r['t_pvalue']:.3g}; "
            f"won {r['seasons_won']}/{r['n_seasons']} seasons")


# ---------------------------------------------------------------- rootogram rule (D8)
def rootogram_rule(obs: np.ndarray, exp: np.ndarray) -> tuple[bool, list[int]]:
    """Two or more neighbouring counts in 1..20 beyond +/-1 in the same direction."""
    gap = np.sqrt(obs) - np.sqrt(exp)
    sign = np.where(gap > 1, 1, np.where(gap < -1, -1, 0))
    hits = []
    for k in range(1, 20):
        if sign[k] != 0 and sign[k] == sign[k + 1]:
            hits += [k, k + 1]
    return (len(hits) > 0), sorted(set(hits))


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def hanging_rootogram(ax, obs, exp, title):
    k = np.arange(1, 21)
    se, so = np.sqrt(exp[k]), np.sqrt(obs[k])
    ax.bar(k, so, bottom=se - so, width=0.8, color=C1_, alpha=0.85, edgecolor=SURF,
           linewidth=1)
    ax.plot(k, se, color=INK, linewidth=2, marker="o", markersize=4)
    ax.axhline(0, color=INK2, linewidth=1)
    for v in (-1, 1):
        ax.axhline(v, color=INK2, linewidth=1, linestyle="--")
    style(ax)
    ax.set_xticks(k)
    ax.set_xlabel("Cases in a county-week", color=INK2)
    ax.set_title(title, color=INK, fontsize=10, loc="left")


# ---------------------------------------------------------------- PIT (Czado et al. 2009)
def pit_hist(Fm1: np.ndarray, F: np.ndarray, nb: int = 10) -> np.ndarray:
    u = np.linspace(0, 1, nb + 1)
    width = np.maximum(F - Fm1, 1e-300)
    cdf = [np.clip((uj - Fm1) / width, 0, 1).mean() for uj in u]
    return np.diff(cdf) * nb       # density; 1 = uniform


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    say("Stage 2 results log (written by src/stage2_summarize.py)")
    say("=" * 78)
    D = load_models(MAIN, require=True)
    pred, fit, kc, draws = D["pred"], D["fit"], D["kcheck"], D["draws"]

    # --------------------------------------------------- integrity and cross-check
    say("\n== Integrity ==")
    n = pred.groupby(["model", "season"]).size()
    say(f"Folds loaded: {len(n)} (6 models x 20 seasons); rows per fold: {n.min()}-{n.max()}")
    obs_check = pred.groupby(["season", "model"])["observed"].sum().unstack()
    assert (obs_check.nunique(axis=1) == 1).all(), "observed counts differ between models"
    ls_py = stats.nbinom.logpmf(pred["observed"], pred["theta"],
                                pred["theta"] / (pred["theta"] + pred["mu"]))
    dmax = float(np.max(np.abs(ls_py - pred["logscore"])))
    say(f"Log score recomputed with scipy: max abs difference from R = {dmax:.2e}")
    assert dmax < 1e-8

    # --------------------------------------------------- C1, C2
    say("\n== C1 (convergence) and C2 (basis size) across the 120 fold fits ==")
    say(f"Converged: {int(fit['converged'].sum())}/{len(fit)}; refits with discrete = FALSE "
        f"(C1 fallback): {int(fit['c1_fallback_discrete_false'].sum())}; "
        f"fits with warnings: {int((fit['n_warnings'] > 0).sum())}")
    c2 = fit[fit["c2_action"] != "none"]
    say(f"Fits where C2 flagged a term and its basis size was doubled: {len(c2)}/{len(fit)}")
    for m, g in c2.groupby("model"):
        still = g["c2_action"].str.contains("still flagged").sum()
        terms = sorted({t.strip() for a in g["c2_action"]
                        for t in a.split("|")[0].replace("doubled:", "").split(";")})
        say(f"  {m}: {len(g)} folds; terms doubled: {', '.join(terms)}; "
            f"still flagged after doubling: {still}")
    kc.to_csv(OUT / "c2_kcheck_all_folds.csv", index=False)
    fit.to_csv(OUT / "fit_records_all_folds.csv", index=False)
    say(f"Fit time per fold (s): median {fit['fit_seconds'].median():.0f}, "
        f"max {fit['fit_seconds'].max():.0f}; total fold time "
        f"{fit['fold_seconds'].sum() / 60:.0f} min")

    # --------------------------------------------------- season scores
    ss = pred.groupby(["model", "season"]).agg(logscore=("logscore", "mean"),
                                                crps=("crps", "mean"),
                                                observed=("observed", "sum"),
                                                predicted=("mu", "sum")).reset_index()
    ss.to_csv(OUT / "season_scores.csv", index=False)
    ls = ss.pivot(index="season", columns="model", values="logscore")
    cr = ss.pivot(index="season", columns="model", values="crps")

    say("\n== Main score: log score (higher = better), mean over 20 held-out seasons ==")
    for m in MAIN:
        say(f"  {LABEL[m]:<28} {ls[m].mean():.4f}")

    # --------------------------------------------------- decision rules
    say("\n== Decision rules (STAGE1_PROPOSAL.md section 5.2) ==")
    rows = []
    r1 = compare(ls, "SW", "S", 0.95)
    r1["rule"] = "R1"
    r1["passes"] = bool(r1["mean_gain"] > 0 and r1["boot_lo"] > 0)
    rows.append(r1)
    say("R1 (weather adds skill beyond the season): " + fmt_cmp(r1))
    say(f"   -> R1 {'PASSES' if r1['passes'] else 'DOES NOT PASS'}: weather "
        f"{'reliably adds' if r1['passes'] else 'did not reliably add'} skill beyond the "
        f"seasonal baseline. (exp(gain) = {r1['exp_gain']:.3f})")
    for x, nm in (("SW_noT", "temperature"), ("SW_noH", "humidity"), ("SW_noP", "precipitation")):
        r = compare(ls, "SW", x, 1 - 0.05 / 3)
        r["rule"] = f"R2 {nm}"
        r["passes"] = bool(r["mean_gain"] > 0 and r["boot_lo"] > 0)
        rows.append(r)
        say(f"R2 ({nm} adds skill on top of the other two): " + fmt_cmp(r))
        say(f"   -> {'PASSES' if r['passes'] else 'DOES NOT PASS'}")
    r3 = compare(ls, "W", "S", 0.95)
    r3["rule"] = "R3"
    r3["passes"] = np.nan
    rows.append(r3)
    say("R3 (weather alone vs the seasonal baseline, no pass/fail): " + fmt_cmp(r3))
    rank = sorted([r for r in rows if r["rule"].startswith("R2")], key=lambda r: -r["mean_gain"])
    say("R2 ranking by gain: " + " > ".join(f"{r['rule'][3:]} ({r['mean_gain']:+.4f})" for r in rank))
    say("R4: the final model is SW (fixed in advance; not re-chosen).")
    pd.DataFrame(rows).to_csv(OUT / "decision_rules.csv", index=False)

    # every model vs S (Figure 3 content, Stage 3 draws it)
    vs = [compare(ls, m, "S", 0.95) for m in MAIN if m != "S"]
    pd.DataFrame(vs).to_csv(OUT / "logscore_gain_vs_S.csv", index=False)
    say("\nLog-score gain of each model over S (95% bootstrap), for reference:")
    for r in vs:
        say("  " + fmt_cmp(r))
    pd.DataFrame([{"season": y, **{f"gain_{m}_vs_S": ls.loc[y, m] - ls.loc[y, "S"]
                                   for m in MAIN if m != "S"},
                   **{f"gain_SW_vs_{x}": ls.loc[y, "SW"] - ls.loc[y, x]
                      for x in ("SW_noT", "SW_noH", "SW_noP")}} for y in SEASONS]
                 ).to_csv(OUT / "logscore_gain_by_season.csv", index=False)

    # --------------------------------------------------- secondary scores
    say("\n== Secondary scores (reported, not used for decisions) ==")
    sec = []
    sw_obs = pred[pred["model"] == "S"].groupby(["season", "week"])["observed"].sum()
    for m in MAIN:
        p = pred[pred["model"] == m]
        sw_pred = p.groupby(["season", "week"])["mu"].sum()
        cov50 = cov90 = 0
        tot_rows = []
        peak_err = []
        for y in SEASONS:
            dr = draws[(m, y)]
            o = sw_obs.loc[y].reindex(dr.index)
            q = dr.quantile([0.05, 0.25, 0.75, 0.95], axis=1).T
            cov90 += int(((o >= q[0.05]) & (o <= q[0.95])).sum())
            cov50 += int(((o >= q[0.25]) & (o <= q[0.75])).sum())
            tot = dr.sum(axis=0)
            tot_rows.append({"model": m, "season": y, "observed_total": int(o.sum()),
                             "predicted_total": float(sw_pred.loc[y].sum()),
                             "total_q05": float(tot.quantile(0.05)),
                             "total_q95": float(tot.quantile(0.95))})
            po = int(o.idxmax())
            pp = int(sw_pred.loc[y].idxmax())
            peak_err.append(abs(pp - po))
        tots = pd.DataFrame(tot_rows)
        sec.append({
            "model": m, "logscore": ls[m].mean(), "crps": cr[m].mean(),
            "crps_skill_vs_S": 1 - cr[m].mean() / cr["S"].mean(),
            "crps_seasons_better_than_S": int((cr[m] < cr["S"]).sum()) if m != "S" else np.nan,
            "statewide_weekly_MAE": float((sw_pred - sw_obs).abs().mean()),
            "statewide_cov50": cov50 / len(sw_obs), "statewide_cov90": cov90 / len(sw_obs),
            "countyweek_cov90": float(((p["observed"] >= p["q05"]) &
                                       (p["observed"] <= p["q95"])).mean()),
            "season_total_pearson": tots["observed_total"].corr(tots["predicted_total"]),
            "season_total_spearman": tots["observed_total"].corr(tots["predicted_total"],
                                                                 method="spearman"),
            "season_total_cov90": float(((tots["observed_total"] >= tots["total_q05"]) &
                                         (tots["observed_total"] <= tots["total_q95"])).mean()),
            "peak_week_abs_error_mean": float(np.mean(peak_err)),
            "peak_week_abs_error_median": float(np.median(peak_err)),
        })
        tots.to_csv(OUT / f"season_totals_{m}.csv", index=False)
    sec = pd.DataFrame(sec)
    sec.to_csv(OUT / "secondary_scores.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 30,
                           "display.float_format", "{:.3f}".format):
        say(sec.to_string(index=False))

    # --------------------------------------------------- C3 (held-out + full)
    say("\n== C3: does the count distribution fit, especially zeros? ==")
    p = pred[pred["model"] == "SW"]
    kmax = int(max(p["observed"].max(), 20))
    exp_h = np.array([stats.nbinom.pmf(k, p["theta"], p["theta"] / (p["theta"] + p["mu"])).sum()
                      for k in range(kmax + 1)])
    obs_h = np.bincount(p["observed"].astype(int), minlength=kmax + 1).astype(float)
    pd.DataFrame({"count": range(kmax + 1), "observed": obs_h, "expected": exp_h,
                  "gap": np.sqrt(obs_h) - np.sqrt(exp_h)}).to_csv(
        OUT / "c3_heldout_rootogram.csv", index=False)
    c3 = []
    full_root = OUT / "c3_full_rootogram.csv"
    parts = [("held-out SW (20 folds pooled)", obs_h, exp_h)]
    if full_root.exists():
        fr = pd.read_csv(full_root)
        parts.insert(0, ("SW fitted to all 20 seasons", fr["observed"].to_numpy(float),
                         fr["expected"].to_numpy(float)))
    else:
        say("  (full-fit rootogram not found: run stage2_full_fit_checks.R first)")
    for name, o, e in parts:
        zo, ze = o[0] / o.sum(), e[0] / o.sum()
        zero_fail = abs(zo - ze) > 0.02
        rf, hits = rootogram_rule(o, e)
        c3.append({"data": name, "observed_zero_share": zo, "expected_zero_share": ze,
                   "zero_diff_pp": 100 * (zo - ze), "zero_rule_fails": zero_fail,
                   "rootogram_rule_fails": rf, "rootogram_counts_flagged": str(hits),
                   **{f"obs_{b}": v for b, v in grouped(o).items()},
                   **{f"exp_{b}": v for b, v in grouped(e).items()}})
        say(f"  {name}: zeros observed {100 * zo:.2f}% vs expected {100 * ze:.2f}% "
            f"(difference {100 * (zo - ze):+.2f} pp; rule: > 2 pp) -> "
            f"{'FAIL' if zero_fail else 'pass'}; rootogram rule -> "
            f"{'FAIL at counts ' + str(hits) if rf else 'pass'}")
        g_o, g_e = grouped(o), grouped(e)
        say("     grouped counts (observed / expected): " +
            "; ".join(f"{b}: {g_o[b]:.0f} / {g_e[b]:.1f}" for b in g_o))
    c3 = pd.DataFrame(c3)
    c3.to_csv(OUT / "c3_summary.csv", index=False)
    c3_failed = bool((c3["zero_rule_fails"] | c3["rootogram_rule_fails"]).any())
    complete = len(parts) == 2
    verdict = ("FAIL: run S7 (zero-inflated Poisson)" if c3_failed else
               "PASS: S7 not triggered" if complete else "INCOMPLETE")
    (OUT / "c3_decision.txt").write_text(f"C3: {verdict}\n", encoding="utf-8")
    say(f"  C3 overall: {verdict}")

    fig, axes = plt.subplots(1, len(parts), figsize=(5.2 * len(parts), 3.6), sharey=True,
                             facecolor=SURF)
    axes = np.atleast_1d(axes)
    for ax, (name, o, e) in zip(axes, parts):
        hanging_rootogram(ax, o, e, f"{name}\nzeros: {100 * o[0] / o.sum():.1f}% observed, "
                                    f"{100 * e[0] / o.sum():.1f}% expected")
    axes[0].set_ylabel("sqrt(frequency)", color=INK2)
    fig.suptitle("C3 hanging rootogram, SW (counts 1-20). Bars hang from the expected curve;\n"
                 "a bar ending outside the dashed +/-1 lines is a misfit", color=INK, fontsize=9,
                 x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "c3_rootogram.png", dpi=150, facecolor=SURF)
    plt.close(fig)

    # --------------------------------------------------- C4
    say("\n== C4: honest uncertainty (90% intervals should cover 85-95%) ==")
    c4 = sec[["model", "countyweek_cov90", "statewide_cov90", "statewide_cov50"]].copy()
    c4["countyweek_ok"] = c4["countyweek_cov90"].between(0.85, 0.95)
    c4["statewide_ok"] = c4["statewide_cov90"].between(0.85, 0.95)
    c4.to_csv(OUT / "c4_coverage.csv", index=False)
    for _, r in c4.iterrows():
        say(f"  {LABEL[r['model']]:<28} county-week 90%: {100 * r['countyweek_cov90']:.1f}% "
            f"({'ok' if r['countyweek_ok'] else 'OUTSIDE 85-95'}); statewide-week 90%: "
            f"{100 * r['statewide_cov90']:.1f}% ({'ok' if r['statewide_ok'] else 'OUTSIDE 85-95'}); "
            f"statewide 50%: {100 * r['statewide_cov50']:.1f}%")
    pit_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True, facecolor=SURF)
    for ax, m in zip(axes, ["S", "SW"]):
        q = pred[pred["model"] == m]
        h = pit_hist(q["F_ym1"].to_numpy(), q["F_y"].to_numpy())
        pit_rows += [{"model": m, "bin": i + 1, "density": v} for i, v in enumerate(h)]
        ax.bar(np.arange(10) / 10 + 0.05, h, width=0.096, color=C1_, edgecolor=SURF)
        ax.axhline(1, color=INK, linewidth=1.5, linestyle="--")
        style(ax)
        ax.set_title(f"{LABEL[m]}: held-out PIT", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("PIT value", color=INK2)
    axes[0].set_ylabel("density (1 = calibrated)", color=INK2)
    fig.suptitle("C4 PIT histograms (non-randomized, Czado et al. 2009). U-shape = over-"
                 "confident; hump = under-confident", color=INK, fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "c4_pit_histogram.png", dpi=150, facecolor=SURF)
    plt.close(fig)
    pd.DataFrame(pit_rows).to_csv(OUT / "c4_pit_histogram.csv", index=False)
    say("  PIT histogram densities (bins 0-0.1 ... 0.9-1):")
    for m in ["S", "SW"]:
        say(f"    {m}: " + " ".join(f"{r['density']:.2f}" for r in pit_rows if r["model"] == m))

    # --------------------------------------------------- C5, C6 (from the full fit)
    say("\n== C5: leftover week-to-week correlation (SW, all 20 seasons, 11 counties) ==")
    f5 = OUT / "c5_autocorrelation.csv"
    if f5.exists():
        a5 = pd.read_csv(f5)
        pooled = a5[a5["county"].str.startswith("ALL")]
        say("  pooled: " + "; ".join(f"lag {int(r.lag)}: {r.autocorrelation:.3f}"
                                     for r in pooled.itertuples()))
        lag1 = float(pooled.loc[pooled["lag"] == 1, "autocorrelation"].iloc[0])
        say(f"  lag-1 {'>' if lag1 > 0.2 else '<='} 0.2 -> Figure 4 season-block bootstrap "
            f"{'IS' if lag1 > 0.2 else 'is not'} triggered (Stage 3); Figure 4 intervals "
            f"labelled 'approximate' either way")
        by = a5[(~a5["county"].str.startswith("ALL")) & (a5["lag"] == 1)]
        say("  lag 1 by county: " + "; ".join(f"{r.county} {r.autocorrelation:.2f}"
                                              for r in by.itertuples()))
    say("\n== C6: season / weather overlap (concurvity, 'estimate' decides, D9) ==")
    f6 = OUT / "c6_concurvity.csv"
    if f6.exists():
        a6 = pd.read_csv(f6)
        for r in a6.itertuples():
            flag = ""
            if r.measure == "estimate":
                flag = (" -> FLAG: not separable from the season"
                        if max(r.weather_explained_by_season, r.season_explained_by_weather) > 0.8
                        else " -> not flagged")
            say(f"  {r.measure:<8} {r.weather_term}: weather explained by season "
                f"{r.weather_explained_by_season:.3f}; season explained by weather "
                f"{r.season_explained_by_weather:.3f}{flag}")
    for f in ("full_fit_info.csv", "full_fit_kcheck.csv"):
        if (OUT / f).exists():
            say(f"\n  {f}:\n" + pd.read_csv(OUT / f).to_string(index=False))

    # --------------------------------------------------- C7
    say("\n== C7: drift over time (season observed / predicted, held-out) ==")
    fig, ax = plt.subplots(figsize=(7, 3.6), facecolor=SURF)
    c7 = []
    for m, col in (("S", C2_), ("SW", C1_)):
        t = pd.read_csv(OUT / f"season_totals_{m}.csv")
        t["ratio"] = t["observed_total"] / t["predicted_total"]
        rho, pv = stats.spearmanr(t["season"], t["ratio"])
        slope = np.polyfit(t["season"], np.log(t["ratio"]), 1)[0]
        c7.append({"model": m, "spearman_rho_ratio_vs_year": rho, "spearman_p": pv,
                   "log_ratio_slope_per_year": slope})
        say(f"  {m}: Spearman rho(ratio, year) = {rho:+.2f} (p = {pv:.3f}); log-ratio slope "
            f"{slope:+.3f} per year (x{np.exp(slope):.3f}/yr)")
        ax.plot(t["season"], t["ratio"], color=col, linewidth=2, marker="o", markersize=6,
                markeredgecolor=SURF, markeredgewidth=1.5, label=LABEL[m])
        ax.annotate(m, (t["season"].iloc[-1], t["ratio"].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", color=INK2, fontsize=9, va="center")
        t.to_csv(OUT / f"c7_season_ratio_{m}.csv", index=False)
    ax.axhline(1, color=INK2, linewidth=1, linestyle="--")
    ax.set_yscale("log")
    ax.set_yticks([0.25, 0.5, 1, 2, 3])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    style(ax)
    ax.set_xticks(SEASONS[::2])
    ax.set_ylabel("observed / predicted (log scale)", color=INK2)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2)
    ax.set_title("C7: statewide season total, observed ÷ held-out prediction",
                 color=INK, fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "c7_drift.png", dpi=150, facecolor=SURF)
    plt.close(fig)
    pd.DataFrame(c7).to_csv(OUT / "c7_drift.csv", index=False)

    # --------------------------------------------------- S2 (sensitivity)
    say("\n== S2 sensitivity: county-specific seasonal timing ==")
    D2 = load_models(S2, require=False)
    if D2 and len(D2["fit"]) == 40:
        ls2 = D2["pred"].groupby(["model", "season"])["logscore"].mean().unstack(0)
        r = compare(ls2, "S2_SW", "S2_S", 0.95)
        r["passes_R1_style"] = bool(r["mean_gain"] > 0 and r["boot_lo"] > 0)
        say("  " + fmt_cmp(r))
        say(f"  -> under S2, weather {'reliably adds' if r['passes_R1_style'] else 'did not reliably add'}"
            f" skill (same rule as R1; sensitivity only, does not change R1)")
        f2 = D2["fit"]
        say(f"  S2 fits: converged {int(f2['converged'].sum())}/40; C1 fallbacks "
            f"{int(f2['c1_fallback_discrete_false'].sum())}; C2 doublings "
            f"{int((f2['c2_action'] != 'none').sum())}; total fold time "
            f"{f2['fold_seconds'].sum() / 60:.0f} min")
        for m in S2:
            say(f"  mean log score {LABEL[m]}: {ls2[m].mean():.4f}")
        both = ls.join(ls2)
        for a, b in (("S2_S", "S"), ("S2_SW", "SW")):
            rr = compare(both, a, b, 0.95)
            say("  (context) " + fmt_cmp(rr))
        pd.DataFrame([r]).to_csv(OUT / "s2_result.csv", index=False)
        D2["fit"].to_csv(OUT / "s2_fit_records.csv", index=False)
    else:
        n2 = 0 if not D2 else len(D2["fit"])
        say(f"  S2 folds complete: {n2}/40 (not summarized)")

    # --------------------------------------------------- S7 (only if C3 failed)
    say("\n== S7 sensitivity: zero-inflated Poisson (run only if C3 fails) ==")
    S7 = [f"S7_{m}" for m in MAIN]
    D7 = load_models(S7, require=False)
    if D7 and len(D7["fit"]) == 120:
        p7 = D7["pred"]
        ls7 = p7.groupby(["model", "season"])["logscore"].mean().unstack(0)
        ls7.columns = [c[3:] for c in ls7.columns]          # S7_SW -> SW, to reuse compare()
        out7 = []
        r = compare(ls7, "SW", "S", 0.95)
        r["rule"] = "R1 (S7)"
        r["passes"] = bool(r["mean_gain"] > 0 and r["boot_lo"] > 0)
        out7.append(r)
        say("  R1 under S7: " + fmt_cmp(r) + f" -> {'passes' if r['passes'] else 'does not pass'}")
        for x, nm in (("SW_noT", "temperature"), ("SW_noH", "humidity"),
                      ("SW_noP", "precipitation")):
            r = compare(ls7, "SW", x, 1 - 0.05 / 3)
            r["rule"] = f"R2 {nm} (S7)"
            r["passes"] = bool(r["mean_gain"] > 0 and r["boot_lo"] > 0)
            out7.append(r)
            say(f"  R2 {nm} under S7: " + fmt_cmp(r) +
                f" -> {'passes' if r['passes'] else 'does not pass'}")
        r = compare(ls7, "W", "S", 0.95)
        r["rule"] = "R3 (S7)"
        out7.append(r)
        say("  R3 under S7: " + fmt_cmp(r))
        for m in MAIN:
            say(f"  mean log score, zero-inflated Poisson {LABEL[m]}: {ls7[m].mean():.4f} "
                f"(negative binomial: {ls[m].mean():.4f})")
        # zeros and rootogram for the zero-inflated SW, held-out
        q = p7[p7["model"] == "S7_SW"]
        lam, pz = q["zip_lambda"].to_numpy(), q["zip_p"].to_numpy()
        nz = -np.expm1(-lam)
        e7 = np.array([(1 - pz).sum()] + [(pz * stats.poisson.pmf(k, lam) / nz).sum()
                                          for k in range(1, kmax + 1)])
        o7 = np.bincount(q["observed"].astype(int), minlength=kmax + 1).astype(float)
        rf, hits = rootogram_rule(o7, e7)
        say(f"  zero-inflated SW held-out: zeros observed {100 * o7[0] / o7.sum():.2f}% vs "
            f"expected {100 * e7[0] / o7.sum():.2f}%; rootogram rule "
            f"{'flags counts ' + str(hits) if rf else 'passes'}")
        f7 = D7["fit"]
        say(f"  S7 fits: converged {int(f7['converged'].sum())}/120; C1 fallbacks "
            f"{int(f7['c1_fallback_discrete_false'].sum())}; C2 doublings "
            f"{int((f7['c2_action'] != 'none').sum())}; total fold time "
            f"{f7['fold_seconds'].sum() / 60:.0f} min")
        pd.DataFrame(out7).to_csv(OUT / "s7_results.csv", index=False)
        f7.to_csv(OUT / "s7_fit_records.csv", index=False)
        pd.DataFrame({"count": range(kmax + 1), "observed": o7, "expected": e7}).to_csv(
            OUT / "s7_heldout_rootogram.csv", index=False)
    else:
        n7 = 0 if not D7 else len(D7["fit"])
        say(f"  S7 folds complete: {n7}/120 (not summarized)")

    (OUT / "stage2_results_log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(MP)}/stage2_results_log.txt")


def grouped(v: np.ndarray) -> dict:
    v = np.asarray(v, float)
    return {"0": v[0], "1": v[1], "2": v[2], "3-5": v[3:6].sum(), "6-10": v[6:11].sum(),
            ">10": v[11:].sum()}


if __name__ == "__main__":
    main()
