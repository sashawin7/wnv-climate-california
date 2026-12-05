"""Corrected run (v2, DEVIATIONS.md D21): slide figures in outputs/figures_v2/.

Same layout, style and methods as the Stage 3 figures (src/stage3_figures_1to3.py,
src/stage3_figures_4_2026.py; DEVIATIONS.md D18-D19); only the inputs change:
  - Figure 1 uses no model: the Stage 3 files are copied unchanged;
  - Figures 2-3 and the 2026 chart read the corrected weather-model results (outputs/folds_v2/,
    outputs/stage2_v2/, outputs/stage3_v2/); S (no lag matrix) is the original S;
  - Figure 4 now includes the precipitation panels (shown in mm), which Stage 3 skipped (D20).
Titles state the corrected findings.

Usage: python src/v2_figures.py
"""
from __future__ import annotations

import hashlib
import shutil

import numpy as np
import pandas as pd

import stage3_style
from stage3_style import (BLUE, INK, INK2, MP, MUTED, ORANGE, SLIDE, SURF, footnote, plt,
                          save, style, title_block)

O = MP / "outputs"
FOLDS_ORIG, FOLDS = O / "folds", O / "folds_v2"
OUT2, OUT3 = O / "stage2_v2", O / "stage3_v2"
FIGDIR = O / "figures_v2"
stage3_style.FIGDIR = FIGDIR          # save() writes here
REUSED = {"S", "S1_S", "S2_S"}


def fold(model: str, season: int, suffix: str = ".csv") -> pd.DataFrame:
    base = FOLDS_ORIG if model in REUSED else FOLDS
    return pd.read_csv(base / f"{model}_{season}{suffix}")


# Slide titles and subtitles (plain-language findings, from the corrected results)
TITLES = {
    "fig2": ("Both models get the shape of the season right, but not its size", ""),
    "fig3": ("No weather model beat the season-only baseline", None),     # subtitle computed
    "fig4": ("Warm weeks 1-2 months and wet weeks 3-4 months earlier raise risk",
             "What SW learned from 2006-2025. These shapes did not make its predictions better "
             "than season alone (Figure 3)"),
    "f26": ("Early 2026: weather helped slightly, within the range of past seasons",
            "Weeks {w0}-{w1} only (June to August), before the usual statewide peak. "
            "{obs} cases observed; S predicted {s:.0f}, SW {sw:.0f}"),
}
CORRECTED = "Corrected run: separate lag-matrix copy per weather term (D21)"


# ------------------------------------------------------------------ Figure 1 (copied)
def fig1() -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        src = O / "figures" / f"fig1_seasonality.{ext}"
        dst = FIGDIR / src.name
        shutil.copy2(src, dst)
        h = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (src, dst)]
        assert h[0] == h[1]


# ------------------------------------------------------------------ Figure 2
FIG2_SEASONS = [(2014, "2014: largest season"), (2006, "2006: typical season"),
                (2019, "2019: typical season"), (2025, "2025: one of the smallest")]


def fig2() -> None:
    cov = pd.read_csv(OUT2 / "c4_coverage.csv").set_index("model")["statewide_cov90"]
    fig, axes = plt.subplots(2, 2, figsize=SLIDE, facecolor=SURF, sharex=True)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.74, bottom=0.16, hspace=0.42, wspace=0.14)
    rows = []
    for ax, (yr, lab) in zip(axes.ravel(), FIG2_SEASONS):
        obs = None
        tot = {}
        for m, col in (("S", ORANGE), ("SW", BLUE)):
            p = fold(m, yr)
            d = fold(m, yr, "_statewide_draws.csv").set_index("week")
            pred = p.groupby("week")["mu"].sum()
            o = p.groupby("week")["observed"].sum()
            obs = o if obs is None else obs
            assert (obs == o).all()
            q = d.quantile([0.05, 0.95], axis=1).T
            ax.fill_between(q.index, q[0.05], q[0.95], color=col, alpha=0.20, linewidth=0)
            ax.plot(pred.index, pred.values, color=col, linewidth=3)
            tot[m] = pred.sum()
            rows += [{"season": yr, "model": m, "week": w, "observed": int(obs[w]),
                      "predicted_mean": pred[w], "band_q05": q.loc[w, 0.05],
                      "band_q95": q.loc[w, 0.95]} for w in pred.index]
        ax.plot(obs.index, obs.values, color=INK, linewidth=1.5, marker="o", markersize=6,
                markeredgecolor=SURF, markeredgewidth=1.2, zorder=5)
        style(ax)
        ax.set_title(lab, loc="left", color=INK, fontsize=17, fontweight="bold")
        ax.text(0.01, 0.97, f"season total: observed {int(obs.sum())}\n"
                            f"predicted S {tot['S']:.0f}, SW {tot['SW']:.0f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=13, color=INK2)
        ax.set_ylim(bottom=0)
        ax.set_xlim(22, 44)
        ax.set_xticks([22, 26, 30, 34, 38, 42])
    for ax in axes[1]:
        ax.set_xlabel("Week of the year (MMWR week)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Cases per week")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    s_ok = 0.85 <= cov["S"] <= 0.95
    sw_ok = 0.85 <= cov["SW"] <= 0.95
    handles = [Line2D([], [], color=BLUE, linewidth=3, label="SW: season + weather"),
               Patch(color=BLUE, alpha=0.25, label=f"SW 90% band{'' if sw_ok else ': too narrow'} "
                                                    f"(held {100 * cov['SW']:.0f}% of weeks)"),
               Line2D([], [], color=ORANGE, linewidth=3, label="S: season only"),
               Patch(color=ORANGE, alpha=0.25, label=f"S 90% band{'' if s_ok else ': too narrow'} "
                                                      f"(held {100 * cov['S']:.0f}%)"),
               Line2D([], [], color=INK, marker="o", linewidth=1.5, markersize=6,
                      markeredgecolor=SURF, label="Observed")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.06, 0.885), ncol=3,
               frameon=False, fontsize=14, columnspacing=1.5, handlelength=1.8)
    title_block(fig, TITLES["fig2"][0], TITLES["fig2"][1])
    footnote(fig, "Statewide weekly cases. Each season was predicted by models fitted to the other "
                  "19 seasons (2006-2025). Bands: 5th-95th percentile of 1,000 simulations.\n"
                  "Each panel has its own vertical scale. Week 22 is early June, week 44 early "
                  "November. " + CORRECTED + ".")
    save(fig, "fig2_heldout_predictions")
    pd.DataFrame(rows).to_csv(OUT3 / "fig2_statewide_series.csv", index=False)


# ------------------------------------------------------------------ Figure 3
FIG3_ROWS = [("W", "Weather only (W)"), ("SW", "Season + weather (SW)"),
             ("SW_noT", "SW without temperature"), ("SW_noH", "SW without humidity"),
             ("SW_noP", "SW without precipitation")]


def fig3() -> None:
    g = pd.read_csv(OUT2 / "logscore_gain_vs_S.csv").set_index("model")
    assert (g["reference"] == "S").all() and (g["interval_level"] == 0.95).all()
    fig, ax = plt.subplots(figsize=SLIDE, facecolor=SURF)
    fig.subplots_adjust(left=0.27, right=0.84, top=0.72, bottom=0.15)
    ypos = np.arange(len(FIG3_ROWS))[::-1]
    for y, (m, lab) in zip(ypos, FIG3_ROWS):
        r = g.loc[m]
        main = m == "SW"
        ax.plot([r["boot_lo"], r["boot_hi"]], [y, y], color=BLUE, linewidth=4 if main else 3,
                solid_capstyle="round")
        ax.plot(r["mean_gain"], y, "o", color=BLUE, markersize=14 if main else 11,
                markeredgecolor=SURF, markeredgewidth=2, zorder=5)
        ax.text(1.01, y, f"beat S in {int(r['seasons_won'])} of 20", transform=ax.get_yaxis_transform(),
                va="center", ha="left", fontsize=15, color=INK2)
    ax.set_yticks(ypos)
    ax.set_yticklabels([lab for _, lab in FIG3_ROWS], fontsize=16, color=INK)
    ax.get_yticklabels()[1].set_fontweight("bold")
    lo = min(g.loc[[m for m, _ in FIG3_ROWS], "boot_lo"].min(), -0.002)
    hi = max(g.loc[[m for m, _ in FIG3_ROWS], "boot_hi"].max(), 0.002)
    pad = 0.12 * (hi - lo)
    ax.set_xlim(lo - pad, hi + pad)
    ax.axvline(0, color=INK, linewidth=2.5, zorder=1)
    ax.axvspan(0, hi + pad, color="#eaf2fb", zorder=0)
    ax.text(0.03 * (hi - lo), ypos[0] + 0.55, "better than S →", ha="left", va="bottom",
            fontsize=15, color=INK)
    ax.text(-0.03 * (hi - lo), ypos[0] + 0.55, "← worse than S", ha="right", va="bottom",
            fontsize=15, color=INK)
    ax.set_ylim(-0.6, len(FIG3_ROWS) - 0.1)
    style(ax, ygrid=False, xgrid=True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Log-score gain over the season-only model S (per county-week)")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.3f}" if abs(v) > 1e-12 else "0"))
    top = ax.secondary_xaxis("top", functions=(lambda v: 100 * (np.exp(v) - 1),
                                               lambda p: np.log1p(p / 100)))
    top.set_xlabel("% more probability given to what actually happened", color=INK2)
    top.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.1f}%" if abs(v) > 1e-9 else "0%"))
    top.tick_params(colors=INK2)
    gg = g.loc[[m for m, _ in FIG3_ROWS]]
    below, above = int((gg["boot_hi"] < 0).sum()), int((gg["boot_lo"] > 0).sum())
    words = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "all five"}
    sub = (f"Average gain over S with 95% interval. {words[above].capitalize()} lies entirely above zero"
           + (f"; {words[below]} lie{'s' if below == 1 else ''} entirely below it" if below else
              "; every interval includes zero"))
    title_block(fig, TITLES["fig3"][0], sub)
    footnote(fig, "Each model was scored on 20 held-out seasons (2006-2025); intervals: 10,000-resample "
                  "bootstrap over seasons. Zero = exactly as good as S.\n" + CORRECTED + ".")
    save(fig, "fig3_skill_vs_baseline")


# ------------------------------------------------------------------ Figure 4
def fig4() -> None:
    c = pd.read_csv(OUT3 / "fig4_curves.csv")
    c = c[c["route"] == "discrete"].copy()
    fig, axes = plt.subplots(2, 3, figsize=SLIDE, facecolor=SURF)
    fig.subplots_adjust(left=0.08, right=0.985, top=0.76, bottom=0.18, hspace=0.55, wspace=0.34)
    spec = [("Tm", "Temperature", "Weekly mean temperature (°C)", "°C", lambda x: x),
            ("Hm", "Humidity", "Specific humidity (g/kg)", "g/kg", lambda x: x),
            ("Pm", "Precipitation", "Weekly precipitation (mm)", "mm", np.expm1)]
    for j, (v, name, xlab, unit, tx) in enumerate(spec):
        cu = c[(c["variable"] == v) & (c["kind"] == "cumulative lags 0-16")].sort_values("x")
        lg = c[(c["variable"] == v) & (c["kind"].str.startswith("lag-response"))].sort_values("lag")
        ref, hi = tx(cu["reference"].iloc[0]), tx(lg["x"].iloc[0])
        ax = axes[0, j]
        xs = tx(cu["x"].to_numpy())
        if v == "Pm":
            xs = np.log1p(xs)            # plot on log(1 + mm), label ticks in mm
        ax.fill_between(xs, cu["rr_lo"], cu["rr_hi"], color=BLUE, alpha=0.18, linewidth=0)
        ax.plot(xs, cu["rr"], color=BLUE, linewidth=3)
        ax.axhline(1, color=INK, linewidth=1.5)
        xr = np.log1p(ref) if v == "Pm" else ref
        ax.axvline(xr, color=MUTED, linewidth=1, linestyle="--")
        if v == "Pm":
            ticks = [t for t in (0, 1, 3, 10, 30, 100) if np.log1p(t) <= xs.max() * 1.02]
            ax.set_xticks(np.log1p(ticks))
            ax.set_xticklabels([f"{t:g}" for t in ticks])
        ax.set_yscale("log")
        ax.set_ylim(0.1, 10)
        ax.set_yticks([0.1, 0.3, 1, 3, 10])
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.yaxis.set_minor_formatter(plt.NullFormatter())
        style(ax)
        ax.set_title(f"{name}, all 17 weeks", loc="left", color=INK, fontsize=15, fontweight="bold")
        ax.set_xlabel(xlab)
        ax.text(xr, 0.115, f" reference {ref:.1f} {unit}", color=INK2, fontsize=12, va="bottom")
        ax = axes[1, j]
        ax.fill_between(lg["lag"], lg["rr_lo"], lg["rr_hi"], color=BLUE, alpha=0.18, linewidth=0)
        ax.plot(lg["lag"], lg["rr"], color=BLUE, linewidth=3, marker="o", markersize=6,
                markeredgecolor=SURF, markeredgewidth=1.2)
        ax.axhline(1, color=INK, linewidth=1.5)
        style(ax)
        ax.set_xlim(0, 16)
        ax.set_xticks([0, 4, 8, 12, 16])
        ax.set_title(f"One week of {hi:.1f} {unit}", loc="left", color=INK, fontsize=15,
                     fontweight="bold")
        ax.set_xlabel("Weeks before the case week")
    # common y-range for the lag-response row
    lgall = c[c["kind"].str.startswith("lag-response")]
    ylo, yhi = min(lgall["rr_lo"].min(), 0.95), max(lgall["rr_hi"].max(), 1.05)
    for ax in axes[1]:
        ax.set_ylim(ylo - 0.03, yhi + 0.03)
    axes[0, 0].set_ylabel("Rate ratio vs reference")
    axes[1, 0].set_ylabel("Rate ratio vs reference")
    title_block(fig, TITLES["fig4"][0], TITLES["fig4"][1])
    footnote(fig, "SW fitted on all 2006-2025 on-season weeks, other terms held fixed. Top: weather held at "
                  "a value at every lag 0-16, against the median (dashed line);\nbottom: one week at the "
                  "90th percentile, other weeks at the median. Shading: approximate 95% intervals. Rate "
                  "ratio 1 = no change.\nPrecipitation axis on a log(1 + mm) scale. " + CORRECTED + ".")
    save(fig, "fig4_exposure_lag_response")


# ------------------------------------------------------------------ 2026 chart
F26_ROWS = [("W", "Weather only (W)"), ("SW", "Season + weather (SW)"),
            ("SW_noT", "SW without temperature"), ("SW_noH", "SW without humidity"),
            ("SW_noP", "SW without precipitation")]


def fig_2026() -> None:
    sw = pd.read_csv(OUT3 / "final2026_statewide_weekly.csv")
    sc = pd.read_csv(OUT3 / "final2026_scores.csv").set_index("model")
    ls = pd.read_csv(OUT2 / "season_scores.csv").pivot(index="season", columns="model", values="logscore")
    wk = (int(sw["week"].min()), int(sw["week"].max()))
    same = []
    for m in ["S"] + [r[0] for r in F26_ROWS]:
        for y in range(2006, 2026):
            p = fold(m, y)[["week", "logscore"]]
            same.append({"model": m, "season": y, "logscore": p.loc[p["week"].between(*wk), "logscore"].mean()})
    same = pd.DataFrame(same).pivot(index="season", columns="model", values="logscore")
    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.25], left=0.07, right=0.985, top=0.70,
                          bottom=0.19, wspace=0.62)
    ax = fig.add_subplot(gs[0])
    obs = None
    for m, col, lab in (("S", ORANGE, "S: season only"), ("SW", BLUE, "SW: season + weather")):
        g = sw[sw["model"] == m].sort_values("week")
        ax.fill_between(g["week"], g["q05"], g["q95"], color=col, alpha=0.2, linewidth=0)
        ax.plot(g["week"], g["predicted_mean"], color=col, linewidth=3, label=lab)
        obs = g
    ax.plot(obs["week"], obs["observed"], color=INK, linewidth=1.5, marker="o", markersize=7,
            markeredgecolor=SURF, markeredgewidth=1.2, label="Observed 2026", zorder=5)
    style(ax)
    ax.set_xlim(*wk)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Week of the year (MMWR week)")
    ax.set_ylabel("Statewide cases per week")
    ax.set_title("Statewide weekly cases, 2026", loc="left", color=INK, fontsize=16, fontweight="bold")
    ax.legend(frameon=False, fontsize=13, loc="upper left")
    ax = fig.add_subplot(gs[1])
    ypos = np.arange(len(F26_ROWS))[::-1]
    full = ls.sub(ls["S"], axis=0)
    samew = same.sub(same["S"], axis=0)
    for y, (m, lab) in zip(ypos, F26_ROWS):
        ax.scatter(full[m], np.full(20, y + 0.13), s=40, color=MUTED, alpha=0.8, linewidths=0, zorder=2)
        ax.scatter(samew[m], np.full(20, y - 0.13), s=40, facecolors="none", edgecolors=MUTED,
                   linewidths=1.2, zorder=2)
        ax.scatter([sc.loc[m, "gain_vs_S_2026"]], [y], s=220, marker="D", color=BLUE,
                   edgecolors=SURF, linewidths=2, zorder=5)
    ax.axvline(0, color=INK, linewidth=2.5, zorder=1)
    ax.set_yticks(ypos)
    ax.set_yticklabels([lab for _, lab in F26_ROWS], fontsize=14, color=INK)
    ax.tick_params(axis="y", length=0)
    style(ax, ygrid=False, xgrid=True)
    ax.set_xlabel("Log-score gain over S (per county-week)")
    ax.set_title("Gain over S: 2026 vs past seasons", loc="left", color=INK, fontsize=16, fontweight="bold")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="D", color=BLUE, linestyle="", markersize=12, label="2026"),
         Line2D([], [], marker="o", color=MUTED, linestyle="", markersize=7, label="20 held-out seasons"),
         Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=MUTED, linestyle="",
                markersize=7, label=f"same, weeks {wk[0]}-{wk[1]} only")]
    fig.legend(handles=h, frameon=False, fontsize=13, loc="upper left", bbox_to_anchor=(0.40, 0.865),
               ncol=3, handletextpad=0.3, columnspacing=1.2)
    title_block(fig, TITLES["f26"][0], TITLES["f26"][1].format(
        w0=wk[0], w1=wk[1], obs=int(sc.loc["S", "observed_2026"]),
        s=sc.loc["S", "predicted_2026"], sw=sc.loc["SW", "predicted_2026"]))
    footnote(fig, "Six models fitted on all 2006-2025 seasons and scored once on 2026 weeks "
                  f"{wk[0]}-{wk[1]}; weeks 36-39, the last 4 in the CDPH file, were excluded as "
                  "incomplete.\nBands: 90% from 1,000 simulations. Hollow dots re-score the held-out "
                  "seasons over the same weeks (extra context, not pre-specified).\n" + CORRECTED + ".")
    save(fig, "fig_2026_test")


if __name__ == "__main__":
    assert all(t[0] for t in TITLES.values()), "set the slide titles first"
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fig1()
    fig2()
    fig3()
    fig4()
    fig_2026()
    print("wrote Figures 1-4 and the 2026 chart to outputs/figures_v2/")
