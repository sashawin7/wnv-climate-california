"""County-level scoring of the Stage 2 forecasts (DEVIATIONS.md D16). Descriptive only: no
model, rule or decision changes. Reads the existing fold files (weeks 22-44; leave one season
out and forward in time; S, G, L, E, H; h = 1, 2, 4) and writes outputs/stage2/county/.

Counties: every county with >= 1 case in at least 15 of the 20 seasons (18 counties, checked
against the list fixed in D16); the other 40 counties form one pooled group.
Measures per county x model x horizon: log score gain over S (season bootstrap, 95%), mean
absolute error, P(>= 1 case) in weeks with / without cases and its Brier score, season-total
correlation and factor off (log(1 + total)), county-week 50% / 90% coverage.
Usage: python src/stage2_county.py"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MF = Path(__file__).resolve().parents[1]
FOLDS = MF / "outputs" / "stage2" / "folds" / "w22_44"
OUT = MF / "outputs" / "stage2" / "county"
SEED, N_BOOT = 20261128, 10_000
SCHEMES = {"loso": list(range(2006, 2026)), "forward": list(range(2011, 2026))}
MODELS = ["G", "L", "E", "H"]
HORIZONS = [1, 2, 4]
MIN_SEASONS = 15
COUNTIES_D16 = ["Los Angeles", "Orange", "Kern", "Stanislaus", "Riverside", "Fresno", "Butte",
                "San Bernardino", "Sacramento", "Tulare", "San Joaquin", "Yolo", "Merced",
                "Contra Costa", "Madera", "Glenn", "Placer", "Kings"]
OTHER = "Other 40 counties (pooled)"
# Same bootstrap resamples as src/stage2_summarize.py
BOOT = {sch: np.random.default_rng(SEED).integers(0, len(s), size=(N_BOOT, len(s)))
        for sch, s in SCHEMES.items()}
INK, INK2, SURF, GRID = "#191919", "#666666", "#ffffff", "#e6e6e6"
COLOR = {"L": "#f47230", "E": "#00b894"}


def load(model: str, h: int, scheme: str) -> pd.DataFrame:
    parts = []
    for y in SCHEMES[scheme]:
        f = FOLDS / f"{model}_h{h}_{scheme}_{y}.csv.gz"
        parts.append(pd.read_csv(f, usecols=["county", "season", "week", "observed", "mu", "theta",
                                             "logscore", "q05", "q25", "q75", "q95"]))
    d = pd.concat(parts, ignore_index=True)
    if d["theta"].isna().any() or d["mu"].isna().any():
        raise SystemExit(f"{model} h={h} {scheme}: missing mu or theta")
    return d.sort_values(["county", "season", "week"]).reset_index(drop=True)


def select_counties(s: pd.DataFrame) -> list[str]:
    n = s[s["observed"] > 0].groupby("county")["season"].nunique()
    tot = s.groupby("county")["observed"].sum()
    sel = sorted(n[n >= MIN_SEASONS].index, key=lambda c: -tot[c])
    if sorted(sel) != sorted(COUNTIES_D16):
        raise SystemExit(f"county selection differs from D16: {sel}")
    return sel


def measures(m: pd.DataFrame, s: pd.DataFrame, scheme: str) -> dict:
    """m, s: rows of one group (same rows, same order) for the model and for S."""
    seasons = SCHEMES[scheme]
    ls_m = m.groupby("season")["logscore"].mean().reindex(seasons).to_numpy()
    ls_s = s.groupby("season")["logscore"].mean().reindex(seasons).to_numpy()
    d = ls_m - ls_s
    boot = d[BOOT[scheme]].mean(axis=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    y = m["observed"].to_numpy()
    case = y > 0

    def p_any(x):
        th, mu = x["theta"].to_numpy(float), x["mu"].to_numpy(float)
        return 1 - (th / (th + mu)) ** th

    pm, ps = p_any(m), p_any(s)
    tot = m.groupby("season").agg(a=("observed", "sum"), f=("mu", "sum")).reindex(seasons)
    la, lf = np.log1p(tot["a"].to_numpy(float)), np.log1p(tot["f"].to_numpy(float))
    factor = np.exp(np.abs(la - lf))
    corr = float(np.corrcoef(la, lf)[0, 1]) if la.std() > 0 and lf.std() > 0 else np.nan
    return {"logscore_gain": float(d.mean()), "gain_lo": float(lo), "gain_hi": float(hi),
            "seasons_won": int((d > 0).sum()), "n_seasons": len(seasons),
            "mae": float(np.abs(y - m["mu"]).mean()), "mae_S": float(np.abs(y - s["mu"]).mean()),
            "p_any_case_weeks": float(pm[case].mean()) if case.any() else np.nan,
            "p_any_zero_weeks": float(pm[~case].mean()),
            "p_any_case_weeks_S": float(ps[case].mean()) if case.any() else np.nan,
            "p_any_zero_weeks_S": float(ps[~case].mean()),
            "brier": float(((pm - case) ** 2).mean()), "brier_S": float(((ps - case) ** 2).mean()),
            "season_total_corr": corr, "season_total_corr_S": float(np.corrcoef(
                la, np.log1p(s.groupby("season")["mu"].sum().reindex(seasons).to_numpy(float)))[0, 1]),
            "factor_off_median": float(np.median(factor)), "factor_off_max": float(factor.max()),
            "cov90": float(((y >= m["q05"]) & (y <= m["q95"])).mean()),
            "cov50": float(((y >= m["q25"]) & (y <= m["q75"])).mean()),
            "county_weeks": len(y), "case_weeks": int(case.sum()), "cases": int(y.sum())}


def run(scheme: str, sel: list[str]) -> pd.DataFrame:
    s = load("S", 0, scheme)
    s["group"] = np.where(s["county"].isin(sel), s["county"], OTHER)
    out = []
    for model in MODELS:
        for h in HORIZONS:
            m = load(model, h, scheme)
            key = ["county", "season", "week"]
            if not m[key + ["observed"]].equals(s[key + ["observed"]]):
                raise SystemExit(f"{model} h={h} {scheme}: rows differ from S")
            m["group"] = s["group"]
            for g in sel + [OTHER]:
                k = (s["group"] == g).to_numpy()
                out.append({"scheme": scheme, "county": g, "model": model, "h": h,
                            **measures(m[k], s[k], scheme)})
    return pd.DataFrame(out)


def chart(res: pd.DataFrame, order: list[str], path: Path) -> None:
    r = res[(res["scheme"] == "loso") & (res["h"] == 4)]
    fig, ax = plt.subplots(figsize=(8, 7.2), facecolor=SURF)
    ax.set_facecolor(SURF)
    ypos = {c: i for i, c in enumerate(order)}
    off = {"L": -0.17, "E": 0.17}
    for model in ["L", "E"]:
        q = r[r["model"] == model].set_index("county").loc[order]
        y = np.array([ypos[c] for c in order]) + off[model]
        ax.hlines(y, q["gain_lo"], q["gain_hi"], color=COLOR[model], lw=2)
        ax.plot(q["logscore_gain"], y, "o", ms=7, color=COLOR[model], mec=SURF, mew=1.5,
                label={"L": "L (LightGBM, chosen model)", "E": "E (ensemble of G and L)"}[model])
        ax.text(q["gain_hi"].iloc[0] + 0.002, y[0], model, color=INK2, va="center", fontsize=9)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, color=INK, fontsize=9)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(colors=INK2, length=0)
    ax.set_xlabel("Gain in log score over the baseline S, per county-week\n"
                  "(0.01 ≈ 1% more probability on what happened)", color=INK2, fontsize=9)
    ax.set_title("Gain over the baseline by county, 4 weeks ahead\n"
                 "Weeks 22-44, leave one season out. Dots: mean over 20 seasons;\n"
                 "lines: 95% interval. Counties in order of total cases.",
                 color=INK, fontsize=10, loc="left")
    ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURF)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sel = select_counties(load("S", 0, "loso"))
    res = pd.concat([run(sch, sel) for sch in SCHEMES], ignore_index=True)
    res.to_csv(OUT / "county_scores.csv", index=False)
    order = sel + [OTHER]
    chart(res, order, OUT / "fig_county_gain_h4.png")
    cols = ["county", "cases", "case_weeks", "logscore_gain", "gain_lo", "gain_hi", "seasons_won",
            "mae", "mae_S", "p_any_case_weeks", "p_any_zero_weeks", "p_any_case_weeks_S",
            "brier", "brier_S", "season_total_corr", "season_total_corr_S", "factor_off_median",
            "factor_off_max", "cov90", "cov50"]
    for sch in SCHEMES:
        for model in MODELS:
            t = res[(res["scheme"] == sch) & (res["model"] == model) & (res["h"] == 4)]
            t.set_index("county").loc[order].reset_index()[cols].to_csv(
                OUT / f"county_h4_{model}_{sch}.csv", index=False)
    print(f"counties: {', '.join(sel)}; wrote {OUT}")


if __name__ == "__main__":
    main()
