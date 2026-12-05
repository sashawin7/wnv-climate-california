"""Corrected run (v2, DEVIATIONS.md D21): Stage 3 summaries (sensitivity analyses S5, S6, S1, S3,
S8, the 2026 final test, the reproducibility check and the discrete-vs-exact diagnostic).

A copy of src/stage3_summarize.py with the same rules, scores and bootstrap. Only these change:
  - weather-model predictions are read from outputs/folds_v2/ and outputs/stage3_v2/final2026/
    (refitted with a separate lag-matrix copy per te() term); the models with no lag matrix
    (S, S1_S and the S 2026 fit) are read from their original files (D21);
  - the Stage 2 tables it cross-checks are those of outputs/stage2_v2/;
  - the drought term is labelled te(Dm,LmD);
  - the reproducibility check compares one corrected fold, SW 2014
    (outputs/stage3_v2/repro_folds/ vs outputs/folds_v2/).
Fits nothing. Writes tables and a results log to outputs/stage3_v2/.

Rules (STAGE1_PROPOSAL.md section 5.2; DEVIATIONS.md D18): season-level gains, positive =
better; 10,000 bootstrap resamples of the seasons in the comparison, seed 20261113;
"passes" = mean gain > 0 and the interval entirely above 0. R1 and R3 use 95%, R2 98.3%.
An analysis with any missing or failed fit is reported as INCOMPLETE and not computed (D17).

Usage: python src/stage3_summarize.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

MP = Path(__file__).resolve().parent.parent
FOLDS = MP / "outputs" / "folds_v2"
OUT2 = MP / "outputs" / "stage2_v2"
OUT3 = MP / "outputs" / "stage3_v2"
F26 = OUT3 / "final2026"
REPRO = OUT3 / "repro_folds"
# models with no lag matrix: read from the original run's folders (D21)
REUSED = {"S", "S1_S", "S2_S"}
ORIG_FOR = {FOLDS: MP / "outputs" / "folds", F26: MP / "outputs" / "stage3" / "final2026"}


def src_folder(folder: Path, model: str) -> Path:
    return ORIG_FOR.get(folder, folder) if model in REUSED else folder
SEED, N_BOOT = 20261113, 10_000
SEASONS = list(range(2006, 2026))
MAIN = ["S", "W", "SW", "SW_noT", "SW_noH", "SW_noP"]
LABEL = {"S": "S", "W": "W", "SW": "SW", "SW_noT": "SW without temperature",
         "SW_noH": "SW without humidity", "SW_noP": "SW without precipitation",
         "S1_S": "S (forward-in-time)", "S1_SW": "SW (forward-in-time)",
         "S3_SW": "SW with weather anomalies (S3)", "S8_SWD": "SW + drought (S8)"}
R2_LEVEL = 1 - 0.05 / 3
PRED_SUFFIXES = (".csv", "_statewide_draws.csv", "_fit.csv", "_kcheck.csv")

LOG: list[str] = []


def say(s: str = "") -> None:
    print(s)
    LOG.append(s)


# ---------------------------------------------------------------- loading
def fold_state(folder: Path, model: str, season: int) -> str:
    b = src_folder(folder, model) / f"{model}_{season}"
    if Path(f"{b}_FAILED.txt").exists():
        return "failed"
    if all(Path(f"{b}{s}").exists() for s in PRED_SUFFIXES):
        return "done"
    return "missing"


def load_set(folder: Path, models: list[str], seasons: list[int]) -> tuple[dict, list[str]]:
    """Predictions and fit records for every model x season; problems listed, not hidden."""
    preds, fits, problems = [], [], []
    for m in models:
        for y in seasons:
            st = fold_state(folder, m, y)
            if st != "done":
                problems.append(f"{m} {y}: {st}")
                continue
            p = pd.read_csv(src_folder(folder, m) / f"{m}_{y}.csv")
            p["model"] = m
            preds.append(p)
            fits.append(pd.read_csv(src_folder(folder, m) / f"{m}_{y}_fit.csv"))
    D = {}
    if preds:
        D = {"pred": pd.concat(preds, ignore_index=True),
             "fit": pd.concat(fits, ignore_index=True)}
    return D, problems


def season_table(pred: pd.DataFrame, col: str, weeks: tuple[int, int] | None = None) -> pd.DataFrame:
    p = pred if weeks is None else pred[pred["week"].between(*weeks)]
    return p.groupby(["season", "model"])[col].mean().unstack("model")


# ---------------------------------------------------------------- comparisons
def compare(tab: pd.DataFrame, a: str, b: str, level: float, seasons: list[int],
            higher_better: bool = True) -> dict:
    sa = tab.loc[seasons, a].to_numpy()
    sb = tab.loc[seasons, b].to_numpy()
    d = sa - sb if higher_better else sb - sa
    idx = np.random.default_rng(SEED).integers(0, len(seasons), size=(N_BOOT, len(seasons)))
    boot = d[idx].mean(axis=1)
    alpha = 1 - level
    lo, hi = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    t = stats.ttest_1samp(d, 0.0)
    tlo, thi = t.confidence_interval(confidence_level=level)
    return {"model": a, "reference": b, "interval_level": level,
            "seasons": f"{min(seasons)}-{max(seasons)}", "n_seasons": len(seasons),
            "mean_gain": d.mean(), "boot_lo": lo, "boot_hi": hi,
            "seasons_won": int((d > 0).sum()), "t_lo": tlo, "t_hi": thi,
            "t_pvalue": t.pvalue, "passes": bool(d.mean() > 0 and lo > 0)}


def fmt(r: dict, unit: str = "") -> str:
    return (f"{LABEL.get(r['model'], r['model'])} vs {LABEL.get(r['reference'], r['reference'])}"
            f" [{r['seasons']}]: mean gain {r['mean_gain']:+.4f}{unit} "
            f"({100 * r['interval_level']:.1f}% bootstrap [{r['boot_lo']:+.4f}, {r['boot_hi']:+.4f}]; "
            f"t-interval [{r['t_lo']:+.4f}, {r['t_hi']:+.4f}], p = {r['t_pvalue']:.3g}); "
            f"won {r['seasons_won']}/{r['n_seasons']} -> {'PASSES' if r['passes'] else 'does not pass'}")


def rules_set(tab: pd.DataFrame, seasons: list[int], higher_better: bool, tag: str) -> list[dict]:
    out = []
    r = compare(tab, "SW", "S", 0.95, seasons, higher_better)
    r["rule"] = "R1"
    out.append(r)
    for x, nm in (("SW_noT", "temperature"), ("SW_noH", "humidity"), ("SW_noP", "precipitation")):
        r = compare(tab, "SW", x, R2_LEVEL, seasons, higher_better)
        r["rule"] = f"R2 {nm}"
        out.append(r)
    r = compare(tab, "W", "S", 0.95, seasons, higher_better)
    r["rule"] = "R3 (no pass/fail)"
    r["passes"] = np.nan
    out.append(r)
    for r in out:
        r["analysis"] = tag
        line = fmt(r)
        if r["rule"].startswith("R3"):
            line = line.rsplit(" -> ", 1)[0] + " (R3: reported, no pass/fail)"
        say(f"  {r['rule']}: {line}")
    return out


def fit_summary(fit: pd.DataFrame) -> str:
    return (f"converged {int(fit['converged'].sum())}/{len(fit)}; C2 doublings "
            f"{int((fit['c2_action'] != 'none').sum())} (still flagged after doubling: "
            f"{int(fit['c2_action'].str.contains('still flagged').sum())}); fits with warnings "
            f"{int((fit['n_warnings'] > 0).sum())}; total time {fit['fold_seconds'].sum() / 60:.1f} min")


# ---------------------------------------------------------------- main
def main() -> None:
    say("Stage 3 results log, CORRECTED RUN v2 (written by src/v2_summarize_stage3.py)")
    say("Weather models refitted with a separate copy of the lag matrix for each te() term "
        "(DEVIATIONS.md D21); S, S1_S and the S 2026 fit reused from the original run.")
    say("=" * 78)
    D, prob = load_set(FOLDS, MAIN, SEASONS)
    assert not prob, f"Stage 2 main folds incomplete: {prob}"
    pred = D["pred"]
    ls = season_table(pred, "logscore")
    cr = season_table(pred, "crps")
    # cross-check against the saved Stage 2 tables (nothing in Stage 2 is changed)
    ss2 = pd.read_csv(OUT2 / "season_scores.csv")
    chk = ss2.pivot(index="season", columns="model", values="logscore")[MAIN]
    assert np.allclose(chk.to_numpy(), ls[MAIN].to_numpy(), atol=1e-12)
    r1 = compare(ls, "SW", "S", 0.95, SEASONS)
    dr2 = pd.read_csv(OUT2 / "decision_rules.csv").set_index("rule")
    assert abs(r1["boot_lo"] - dr2.loc["R1", "boot_lo"]) < 1e-12, "bootstrap does not reproduce Stage 2"
    say("Check: season scores and the R1 bootstrap interval reproduce Stage 2 exactly.")
    all_rules: list[dict] = []

    # ------------------------------------------------ S5 by period
    say("\n== S5: results by period (re-scoring saved held-out predictions) ==")
    for lo, hi in ((2006, 2014), (2015, 2025)):
        say(f" Period {lo}-{hi} ({hi - lo + 1} seasons):")
        all_rules += rules_set(ls, list(range(lo, hi + 1)), True, f"S5 {lo}-{hi}")

    # ------------------------------------------------ S6 CRPS
    say("\n== S6: CRPS instead of the log score (gain = reference CRPS - model CRPS) ==")
    all_rules += rules_set(cr, SEASONS, False, "S6 CRPS")
    say("  mean CRPS: " + "; ".join(f"{m} {cr[m].mean():.4f}" for m in MAIN))

    # ------------------------------------------------ S1 forward-in-time
    say("\n== S1: forward-in-time testing (train on earlier seasons only, test 2011-2025) ==")
    s1_seasons = list(range(2011, 2026))
    D1, p1 = load_set(FOLDS, ["S1_S", "S1_SW"], s1_seasons)
    if p1:
        say(f"  INCOMPLETE: {len(p1)} of 30 fits missing or failed ({'; '.join(p1)}). Not computed.")
        all_rules.append({"analysis": "S1", "rule": "R1 (forward-in-time)", "status": "INCOMPLETE",
                          "detail": "; ".join(p1)})
    else:
        t1 = season_table(D1["pred"], "logscore").rename(columns={"S1_S": "S", "S1_SW": "SW"})
        r = compare(t1, "SW", "S", 0.95, s1_seasons)
        r["rule"] = "R1 (forward-in-time)"
        r["analysis"] = "S1"
        all_rules.append(r)
        say("  " + fmt(r))
        say(f"  mean log score: S {t1['S'].mean():.4f}, SW {t1['SW'].mean():.4f}")
        rc = compare(ls, "SW", "S", 0.95, s1_seasons)
        say("  (context, not a rule) leave-one-season-out SW vs S on the same 15 seasons: "
            f"{rc['mean_gain']:+.4f} [{rc['boot_lo']:+.4f}, {rc['boot_hi']:+.4f}]")
        say("  fits: " + fit_summary(D1["fit"]))
        t1.to_csv(OUT3 / "s1_season_logscores.csv")

    # ------------------------------------------------ S3 anomalies
    say("\n== S3: weather as anomalies (normals from the training seasons only) ==")
    D3, p3 = load_set(FOLDS, ["S3_SW"], SEASONS)
    if p3:
        say(f"  INCOMPLETE: {len(p3)} of 20 fits missing or failed ({'; '.join(p3)}). Not computed.")
        all_rules.append({"analysis": "S3", "rule": "R1 (anomalies)", "status": "INCOMPLETE",
                          "detail": "; ".join(p3)})
    else:
        t3 = ls.join(season_table(D3["pred"], "logscore"))
        r = compare(t3, "S3_SW", "S", 0.95, SEASONS)
        r["rule"] = "R1 (anomalies)"
        r["analysis"] = "S3"
        all_rules.append(r)
        say("  " + fmt(r))
        rc = compare(t3, "S3_SW", "SW", 0.95, SEASONS)
        say("  (context, not a rule) " + fmt(rc).rsplit(" -> ", 1)[0])
        say(f"  mean log score: SW with anomalies {t3['S3_SW'].mean():.4f} "
            f"(SW {t3['SW'].mean():.4f}, S {t3['S'].mean():.4f})")
        say("  fits: " + fit_summary(D3["fit"]))
        t3[["S", "SW", "S3_SW"]].to_csv(OUT3 / "s3_season_logscores.csv")

    # ------------------------------------------------ S8 drought
    say("\n== S8: add drought (US Drought Monitor DSCI, lags 0-16) to SW ==")
    D8, p8 = load_set(FOLDS, ["S8_SWD"], SEASONS)
    if p8:
        say(f"  INCOMPLETE: {len(p8)} of 20 fits missing or failed ({'; '.join(p8)}). Not computed.")
        all_rules.append({"analysis": "S8", "rule": "drought adds to SW", "status": "INCOMPLETE",
                          "detail": "; ".join(p8)})
    else:
        t8 = ls.join(season_table(D8["pred"], "logscore"))
        r = compare(t8, "S8_SWD", "SW", 0.95, SEASONS)
        r["rule"] = "drought adds to SW (95%, decides)"
        r["analysis"] = "S8"
        all_rules.append(r)
        say("  " + fmt(r))
        r983 = compare(t8, "S8_SWD", "SW", R2_LEVEL, SEASONS)
        say(f"  (same at 98.3%: [{r983['boot_lo']:+.4f}, {r983['boot_hi']:+.4f}])")
        rc = compare(t8, "S8_SWD", "S", 0.95, SEASONS)
        say("  (context, not a rule) " + fmt(rc).rsplit(" -> ", 1)[0])
        say(f"  mean log score: SW + drought {t8['S8_SWD'].mean():.4f} (SW {t8['SW'].mean():.4f})")
        say("  fits: " + fit_summary(D8["fit"]))
        k8 = pd.concat([pd.read_csv(FOLDS / f"S8_SWD_{y}_kcheck.csv") for y in SEASONS])
        dk = k8[k8["term"] == "te(Dm,LmD)"]
        say(f"  drought surface edf: {dk['edf'].min():.1f}-{dk['edf'].max():.1f} of k' "
            f"{dk['kprime'].max():.0f}; C2 flags on it: {int(dk['flag'].sum())}")
        t8[["S", "SW", "S8_SWD"]].to_csv(OUT3 / "s8_season_logscores.csv")

    pd.DataFrame(all_rules).to_csv(OUT3 / "sensitivity_rules.csv", index=False)

    # ------------------------------------------------ 2026 final test
    say("\n== 2026 final test (six models fitted on 2006-2025, scored once on 2026) ==")
    wk = (F26 / "weeks_2026.txt").read_text(encoding="utf-8") if (F26 / "weeks_2026.txt").exists() else ""
    say("  " + wk.strip().replace("\n", "; "))
    D26, p26 = load_set(F26, MAIN, [2026])
    if p26:
        say(f"  INCOMPLETE: {'; '.join(p26)}. Gains involving a missing model are not computed.")
    if D26:
        p = D26["pred"]
        weeks = (int(p["week"].min()), int(p["week"].max()))
        sc = p.groupby("model").agg(logscore=("logscore", "mean"), crps=("crps", "mean"),
                                    observed=("observed", "sum"), predicted=("mu", "sum"))
        ho_full = ls.sub(ls["S"], axis=0)                       # held-out gains, weeks 22-44
        ls_w = season_table(pred, "logscore", weeks)            # extra context, same weeks
        ho_same = ls_w.sub(ls_w["S"], axis=0)
        rows = []
        for m in MAIN:
            if m not in sc.index:
                continue
            g26 = sc.loc[m, "logscore"] - sc.loc["S", "logscore"] if "S" in sc.index else np.nan
            row = {"model": m, "logscore_2026": sc.loc[m, "logscore"], "crps_2026": sc.loc[m, "crps"],
                   "observed_2026": int(sc.loc[m, "observed"]), "predicted_2026": sc.loc[m, "predicted"],
                   "gain_vs_S_2026": g26}
            if m != "S":
                for nm, h in (("heldout_full_season", ho_full[m]), ("heldout_same_weeks", ho_same[m])):
                    row[f"{nm}_min"] = h.min()
                    row[f"{nm}_median"] = h.median()
                    row[f"{nm}_max"] = h.max()
                    row[f"{nm}_n_below_2026"] = int((h < g26).sum())
            rows.append(row)
        t26 = pd.DataFrame(rows)
        t26.to_csv(OUT3 / "final2026_scores.csv", index=False)
        say(f"  scored weeks {weeks[0]}-{weeks[1]}, {p['county'].nunique()} counties, "
            f"{len(p) // p['model'].nunique()} county-weeks per model")
        for r in t26.itertuples():
            line = (f"  {LABEL[r.model]:<26} log score {r.logscore_2026:.4f}; CRPS {r.crps_2026:.4f}; "
                    f"observed {r.observed_2026}, predicted {r.predicted_2026:.1f}")
            if r.model != "S":
                line += (f"; gain vs S {r.gain_vs_S_2026:+.4f} (held-out seasons, weeks 22-44: "
                         f"{r.heldout_full_season_min:+.4f} to {r.heldout_full_season_max:+.4f}, "
                         f"2026 above {r.heldout_full_season_n_below_2026}/20; same weeks "
                         f"{weeks[0]}-{weeks[1]}: {r.heldout_same_weeks_min:+.4f} to "
                         f"{r.heldout_same_weeks_max:+.4f}, 2026 above "
                         f"{r.heldout_same_weeks_n_below_2026}/20)")
            say(line)
        # statewide weekly series and secondary scores, 2026
        sw_rows, sec = [], []
        for m in sc.index:
            q = p[p["model"] == m]
            obs = q.groupby("week")["observed"].sum()
            prd = q.groupby("week")["mu"].sum()
            dr = pd.read_csv(src_folder(F26, m) / f"{m}_2026_statewide_draws.csv").set_index("week")
            qq = dr.quantile([0.05, 0.25, 0.75, 0.95], axis=1).T
            tot = dr.sum(axis=0)
            for w in obs.index:
                sw_rows.append({"model": m, "week": w, "observed": int(obs[w]), "predicted_mean": prd[w],
                                "q05": qq.loc[w, 0.05], "q25": qq.loc[w, 0.25],
                                "q75": qq.loc[w, 0.75], "q95": qq.loc[w, 0.95]})
            sec.append({"model": m, "statewide_weekly_MAE": float((prd - obs).abs().mean()),
                        "statewide_cov90": float(((obs >= qq[0.05]) & (obs <= qq[0.95])).mean()),
                        "statewide_cov50": float(((obs >= qq[0.25]) & (obs <= qq[0.75])).mean()),
                        "total_observed": int(obs.sum()), "total_predicted": float(prd.sum()),
                        "total_q05": float(tot.quantile(0.05)), "total_q95": float(tot.quantile(0.95)),
                        "countyweek_cov90": float(((q["observed"] >= q["q05"]) &
                                                   (q["observed"] <= q["q95"])).mean())})
        pd.DataFrame(sw_rows).to_csv(OUT3 / "final2026_statewide_weekly.csv", index=False)
        sec = pd.DataFrame(sec)
        sec.to_csv(OUT3 / "final2026_secondary.csv", index=False)
        say("  statewide (weeks %d-%d): " % weeks + "; ".join(
            f"{r.model}: total observed {r.total_observed} vs predicted {r.total_predicted:.0f} "
            f"(90% {r.total_q05:.0f}-{r.total_q95:.0f}), weekly MAE {r.statewide_weekly_MAE:.1f}, "
            f"90% band held {100 * r.statewide_cov90:.0f}% of weeks" for r in sec.itertuples()))
        # held-out seasons' observed / predicted over the same weeks (context for size)
        so = pred[(pred["model"] == "SW") & pred["week"].between(*weeks)].groupby("season")[["observed", "mu"]].sum()
        so["ratio"] = so["observed"] / so["mu"]
        so.to_csv(OUT3 / "heldout_same_weeks_totals_SW.csv")
        r26 = sec.set_index("model").loc["SW", "total_observed"] / sec.set_index("model").loc["SW", "total_predicted"] \
            if "SW" in sec["model"].values else np.nan
        say(f"  (context) observed/predicted for SW over weeks {weeks[0]}-{weeks[1]}: 2026 {r26:.2f}; "
            f"held-out seasons {so['ratio'].min():.2f}-{so['ratio'].max():.2f} (median {so['ratio'].median():.2f})")
        say("  fits: " + fit_summary(D26["fit"]))
        f2 = pd.read_csv(OUT2 / "full_fit_info.csv")
        sw26 = D26["fit"].set_index("model")
        if "SW" in sw26.index:
            say(f"  check: SW 2026 refit theta {float(sw26.loc['SW', 'theta']):.6f}, edf "
                f"{float(sw26.loc['SW', 'edf_total']):.3f}; Stage 2 full SW fit (same data) theta "
                f"{f2['theta'].iloc[0]:.6f}, edf {f2['edf_total'].iloc[0]:.3f}")

    # ------------------------------------------------ Figure 4 diagnostic (D19)
    say("\n== Figure 4 inputs and the discrete-vs-exact diagnostic (D19) ==")
    fc = OUT3 / "fig4_curves.csv"
    if fc.exists():
        c = pd.read_csv(fc)
        dsc = c[c["route"] == "discrete"].reset_index(drop=True)
        exa = c[c["route"] == "exact"].reset_index(drop=True)
        dsc["abs_diff_log_rr"] = (dsc["log_rr"] - exa["log_rr"]).abs()
        for (v, k), g in dsc.groupby(["variable", "kind"]):
            say(f"  {v} {k}: rate ratio range {g['rr'].min():.3f}-{g['rr'].max():.3f}; "
                f"max |discrete - exact| log RR {g['abs_diff_log_rr'].max():.3f}")
        de = OUT3 / "fig4_curves_discrete_vs_exact.csv"
        if de.exists():
            say("  discrete vs exact prediction, SW fitted on 2006-2025 (2,000 training rows):")
            for r in pd.read_csv(de).itertuples():
                say(f"    {r.term}: max |diff| {r.max_abs_contribution_diff:.4f}, mean "
                    f"{r.mean_abs_contribution_diff:.4f}")
    else:
        say("  fig4_curves.csv not found: Figure 4 not produced.")

    # ------------------------------------------------ reproducibility
    say("\n== Reproducibility: corrected fold SW 2014 refitted from scratch into outputs/stage3_v2/repro_folds/ ==")
    rep = []
    for m, y in (("SW", 2014),):
        st = fold_state(REPRO, m, y)
        if st != "done":
            say(f"  {m} {y}: {st} (not compared)")
            rep.append({"model": m, "season": y, "status": st})
            continue
        a = pd.read_csv(FOLDS / f"{m}_{y}.csv")
        b = pd.read_csv(REPRO / f"{m}_{y}.csv")
        assert (a[["county", "week"]].to_numpy() == b[["county", "week"]].to_numpy()).all()
        row = {"model": m, "season": y, "status": "compared"}
        for col in ["mu", "theta", "logscore", "crps", "F_y", "F_ym1", "q05", "q25", "q75", "q95"]:
            row[f"maxabs_{col}"] = float((a[col] - b[col]).abs().max())
        row["maxrel_mu"] = float(((a["mu"] - b["mu"]).abs() / a["mu"]).max())
        da = pd.read_csv(FOLDS / f"{m}_{y}_statewide_draws.csv")
        db = pd.read_csv(REPRO / f"{m}_{y}_statewide_draws.csv")
        row["maxabs_draws"] = float((da - db).abs().to_numpy().max())
        row["season_logscore_saved"] = a["logscore"].mean()
        row["season_logscore_refit"] = b["logscore"].mean()
        fa = pd.read_csv(FOLDS / f"{m}_{y}_fit.csv")
        fb = pd.read_csv(REPRO / f"{m}_{y}_fit.csv")
        row["c2_action_same"] = bool(fa["c2_action"].iloc[0] == fb["c2_action"].iloc[0])
        rep.append(row)
        say(f"  {m} {y}: max |diff| predicted mean {row['maxabs_mu']:.3g} (relative {row['maxrel_mu']:.3g}); "
            f"theta {row['maxabs_theta']:.3g}; log score {row['maxabs_logscore']:.3g}; CRPS "
            f"{row['maxabs_crps']:.3g}; quantiles {max(row[f'maxabs_q{q}'] for q in ('05', '25', '75', '95')):.3g}; "
            f"simulation draws {row['maxabs_draws']:.3g}; season log score saved "
            f"{row['season_logscore_saved']:.10f} vs refit {row['season_logscore_refit']:.10f}; "
            f"same C2 action: {row['c2_action_same']}")
    rep = pd.DataFrame(rep)
    rep.to_csv(OUT3 / "repro_check.csv", index=False)
    if (rep["status"] == "compared").all():
        cols = [c for c in rep.columns if c.startswith("maxabs_")]
        say(f"  LARGEST absolute difference in any compared column: {rep[cols].to_numpy().max():.3g}; "
            f"largest relative difference in the predicted mean: {rep['maxrel_mu'].max():.3g}")

    (OUT3 / "stage3_results_log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print(f"\nwrote {(OUT3 / 'stage3_results_log.txt').relative_to(MP)}")


# The reproducibility comparison reads FOLDS / REPRO directly (both v2 folders); SW is not reused.
assert "SW" not in REUSED


if __name__ == "__main__":
    main()
