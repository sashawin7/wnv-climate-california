"""Figure 2 without the 90% simulation bands (corrected run, outputs/figures_v2/).

Same panels, lines, data and style as fig2() in src/v2_figures.py, minus the bands and
any text about them. Writes fig2_heldout_predictions_nobands.{png,svg}; the original
Figure 2 and fig2_statewide_series.csv are not touched.

Usage: python src/v2_fig2_nobands.py
"""
from __future__ import annotations

from matplotlib.lines import Line2D

from v2_figures import (BLUE,FIG2_SEASONS, FIGDIR, INK, INK2, ORANGE, SLIDE, SURF,
                        TITLES, fold, footnote, plt, save, style, title_block)


def fig2_nobands() -> None:
    fig, axes = plt.subplots(2, 2, figsize=SLIDE, facecolor=SURF, sharex=True)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.74, bottom=0.16, hspace=0.42, wspace=0.14)
    for ax, (yr, lab) in zip(axes.ravel(), FIG2_SEASONS):
        obs = None
        tot = {}
        for m, col in (("S", ORANGE), ("SW", BLUE)):
            p = fold(m, yr)
            pred = p.groupby("week")["mu"].sum()
            o = p.groupby("week")["observed"].sum()
            obs = o if obs is None else obs
            assert (obs == o).all()
            ax.plot(pred.index, pred.values, color=col, linewidth=3)
            tot[m] = pred.sum()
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
    handles = [Line2D([], [], color=BLUE, linewidth=3, label="SW: season + weather"),
               Line2D([], [], color=ORANGE, linewidth=3, label="S: season only"),
               Line2D([], [], color=INK, marker="o", linewidth=1.5, markersize=6,
                      markeredgecolor=SURF, label="Observed")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.06, 0.885), ncol=3,
               frameon=False, fontsize=14, columnspacing=1.5, handlelength=1.8)
    title_block(fig, TITLES["fig2"][0], TITLES["fig2"][1])
    footnote(fig, "Statewide weekly cases. Each season was predicted by models fitted to the other "
                  "19 seasons (2006-2025).\n"
                  "Each panel has its own vertical scale. Week 22 is early June, week 44 early "
                  "November.")
    save(fig, "fig2_heldout_predictions_nobands")


if __name__ == "__main__":
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fig2_nobands()
    print("wrote fig2_heldout_predictions_nobands to outputs/figures_v2/")
