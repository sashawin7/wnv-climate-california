"""Stage 3 slide figures 1-3 (ANALYSIS_PLAN.md section 8; DEVIATIONS.md D18).

Figure 1 uses outputs/stage3/fig1_correlations_summary.csv (src/stage3_fig1_data.py, no
model fits). Figures 2 and 3 use saved Stage 2 outputs only (outputs/folds/,
outputs/stage2/logscore_gain_vs_S.csv, outputs/stage2/c4_coverage.csv); nothing is refitted
or rescored.

Writes outputs/figures/fig1_seasonality.{png,svg}, fig2_heldout_predictions.{png,svg},
fig3_skill_vs_baseline.{png,svg}, and outputs/stage3/fig2_statewide_series.csv.
Usage: python src/stage3_figures_1to3.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from stage3_style import (BLUE, INK, INK2, MP, MUTED, ORANGE, SLIDE, SURF, footnote, plt,
                          save, style, title_block)

FOLDS = MP / "outputs" / "folds"
OUT2 = MP / "outputs" / "stage2"
OUT3 = MP / "outputs" / "stage3"


# ------------------------------------------------------------------ Figure 1
def fig1() -> None:
    s = pd.read_csv(OUT3 / "fig1_correlations_summary.csv")
    fig, axes = plt.subplots(1, 3, figsize=SLIDE, sharey=True, facecolor=SURF)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.70, bottom=0.19, wspace=0.08)
    for ax, var in zip(axes, ["Temperature", "Humidity", "Precipitation"]):
        for ver, col, lab in (("raw", ORANGE, "Raw"),
                              ("deseasonalized", BLUE, "Seasonal pattern removed")):
            g = s[(s["variable"] == var) & (s["version"] == ver)].sort_values("lag")
            ax.fill_between(g["lag"], g["q25"], g["q75"], color=col, alpha=0.18, linewidth=0)
            ax.plot(g["lag"], g["mean"], color=col, linewidth=3, label=lab)
        ax.axhline(0, color=INK, linewidth=1.5)
        style(ax)
        ax.set_title(var, loc="left", color=INK, fontsize=19, fontweight="bold")
        ax.set_xticks([0, 4, 8, 12, 16])
        ax.set_xlim(0, 16)
        ax.set_xlabel("Weeks before the case week")
    axes[0].set_ylim(-0.3, 0.4)
    axes[0].set_ylabel("Correlation with weekly incidence")
    # direct labels on the first panel (legend repeated below for all panels)
    g = s[(s["variable"] == "Temperature") & (s["lag"] == 9)].set_index("version")["mean"]
    axes[0].annotate("Raw", (9, g["raw"]), xytext=(0, 12), textcoords="offset points",
                     color=INK, fontsize=15, ha="center")
    axes[0].annotate("Seasonal pattern removed", (9, g["deseasonalized"]), xytext=(0, -26),
                     textcoords="offset points", color=INK, fontsize=15, ha="center")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper left", bbox_to_anchor=(0.07, 0.835), ncol=2, frameon=False)
    title_block(fig, "Weather's link with cases comes from the shared seasonal pattern",
                "Raw correlations reach 0.2-0.3, but fall to about zero at every lag once "
                "each county's\nnormal seasonal pattern is removed")
    footnote(fig, "11 highest-burden counties, on-season weeks 22-44, 2006-2025. Line: average "
                  "of the 11 county correlations; shading: middle half of counties.\n"
                  "Precipitation as log(1 + mm). Seasonal pattern = each county's 2006-2025 "
                  "average for that week of the year.")
    save(fig, "fig1_seasonality")


# ------------------------------------------------------------------ Figure 2
FIG2_SEASONS = [(2014, "2014: largest season"), (2006, "2006: typical season"),
                (2019, "2019: typical season"), (2025, "2025: one of the smallest")]


def fig2() -> None:
    cov = pd.read_csv(OUT2 / "c4_coverage.csv").set_index("model")["statewide_cov90"]
    fig, axes = plt.subplots(2, 2, figsize=SLIDE, facecolor=SURF, sharex=True)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.74, bottom=0.16, hspace=0.42,
                        wspace=0.14)
    rows = []
    for ax, (yr, lab) in zip(axes.ravel(), FIG2_SEASONS):
        obs = None
        tot = {}
        for m, col in (("S", ORANGE), ("SW", BLUE)):
            p = pd.read_csv(FOLDS / f"{m}_{yr}.csv")
            d = pd.read_csv(FOLDS / f"{m}_{yr}_statewide_draws.csv").set_index("week")
            pred = p.groupby("week")["mu"].sum()
            o = p.groupby("week")["observed"].sum()
            obs = o if obs is None else obs
            assert (obs == o).all()
            q = d.quantile([0.05, 0.95], axis=1).T
            ax.fill_between(q.index, q[0.05], q[0.95], color=col, alpha=0.20, linewidth=0,
                            step=None)
            ax.plot(pred.index, pred.values, color=col, linewidth=3)
            tot[m] = pred.sum()
            rows += [{"season": yr, "model": m, "week": w, "observed": int(obs[w]),
                      "predicted_mean": pred[w], "band_q05": q.loc[w, 0.05],
                      "band_q95": q.loc[w, 0.95]} for w in pred.index]
        ax.plot(obs.index, obs.values, color=INK, linewidth=1.5, marker="o", markersize=6,
                markeredgecolor=SURF, markeredgewidth=1.2, zorder=5)
        style(ax)
        ax.set_title(lab, loc="left", color=INK, fontsize=17, fontweight="bold")
        ax.text(0.99, 0.97, f"season total: observed {int(obs.sum())}\n"
                            f"predicted S {tot['S']:.0f}, SW {tot['SW']:.0f}",
                transform=ax.transAxes, ha="right", va="top", fontsize=13, color=INK2)
        ax.set_ylim(bottom=0)
        ax.set_xlim(22, 44)
        ax.set_xticks([22, 26, 30, 34, 38, 42])
    for ax in axes[1]:
        ax.set_xlabel("Week of the year (MMWR week)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Cases per week")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Line2D([], [], color=BLUE, linewidth=3, label="SW: season + weather"),
               Patch(color=BLUE, alpha=0.25, label=f"SW 90% band (held {100 * cov['SW']:.0f}% "
                                                    "of weeks)"),
               Line2D([], [], color=ORANGE, linewidth=3, label="S: season only"),
               Patch(color=ORANGE, alpha=0.25, label=f"S 90% band: too narrow (held "
                                                      f"{100 * cov['S']:.0f}%)"),
               Line2D([], [], color=INK, marker="o", linewidth=1.5, markersize=6,
                      markeredgecolor=SURF, label="Observed")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.06, 0.885), ncol=3,
               frameon=False, fontsize=14, columnspacing=1.5, handlelength=1.8)
    title_block(fig, "Both models get the shape of the season right, but not its size")
    footnote(fig, "Statewide weekly cases. Each season was predicted by models fitted to the "
                  "other 19 seasons (2006-2025). Bands: 5th-95th percentile of 1,000 "
                  "simulations.\nEach panel has its own vertical scale. Week 22 is early June, "
                  "week 44 early November.")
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
    ax.axvline(0, color=INK, linewidth=2.5, zorder=1)
    ax.axvspan(0, 0.004, color="#eaf2fb", zorder=0)
    ax.text(0.0002, ypos[0] + 0.55, "better than S →", ha="left", va="bottom",
            fontsize=15, color=INK)
    ax.text(-0.0002, ypos[0] + 0.55, "← worse than S", ha="right", va="bottom",
            fontsize=15, color=INK)
    ax.set_xlim(-0.0125, 0.004)
    ax.set_ylim(-0.6, len(FIG3_ROWS) - 0.1)
    style(ax, ygrid=False, xgrid=True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Log-score gain over the season-only model S (per county-week)")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.3f}" if v else "0"))
    top = ax.secondary_xaxis("top", functions=(lambda v: 100 * (np.exp(v) - 1),
                                               lambda p: np.log1p(p / 100)))
    top.set_xlabel("% more probability given to what actually happened", color=INK2)
    top.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.1f}%" if abs(v) > 1e-9 else "0%"))
    top.tick_params(colors=INK2)
    title_block(fig, "No weather model reliably beat the season-only baseline",
                "Average gain over S with 95% interval. Every interval reaches below zero, "
                "and four lie entirely below it")
    footnote(fig, "Each model was scored on 20 held-out seasons (2006-2025); intervals: "
                  "10,000-resample bootstrap over seasons. Zero = exactly as good as S.")
    save(fig, "fig3_skill_vs_baseline")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    print("wrote Figures 1-3 to outputs/figures/")
