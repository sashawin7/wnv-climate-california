"""Figure 3 without the "beat S in N of 20" labels (corrected run, outputs/figures_v2/).

Same data, layout and style as fig3() in src/v2_figures.py, minus the right-hand labels;
a right margin is kept for balance. Writes fig3_skill_vs_baseline_nowins.{png,svg}; the
original Figure 3 is not touched.

Usage: python src/v2_fig3_nowins.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from v2_figures import (BLUE, CORRECTED, FIG3_ROWS, FIGDIR, INK, INK2, OUT2, SLIDE, SURF, TITLES,
                        footnote, plt, save, style, title_block)


def fig3_nowins() -> None:
    g = pd.read_csv(OUT2 / "logscore_gain_vs_S.csv").set_index("model")
    assert (g["reference"] == "S").all() and (g["interval_level"] == 0.95).all()
    fig, ax = plt.subplots(figsize=SLIDE, facecolor=SURF)
    fig.subplots_adjust(left=0.27, right=0.90, top=0.72, bottom=0.15)
    ypos = np.arange(len(FIG3_ROWS))[::-1]
    for y, (m, lab) in zip(ypos, FIG3_ROWS):
        r = g.loc[m]
        main = m == "SW"
        ax.plot([r["boot_lo"], r["boot_hi"]], [y, y], color=BLUE, linewidth=4 if main else 3,
                solid_capstyle="round")
        ax.plot(r["mean_gain"], y, "o", color=BLUE, markersize=14 if main else 11,
                markeredgecolor=SURF, markeredgewidth=2, zorder=5)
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
    save(fig, "fig3_skill_vs_baseline_nowins")


if __name__ == "__main__":
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fig3_nowins()
    print("wrote fig3_skill_vs_baseline_nowins to outputs/figures_v2/")
