"""Stage 3: Figure 4 (exposure-response and lag-response from SW fitted on 2006-2025) and
the 2026 final-test chart (DEVIATIONS.md D18-D20).

Reads outputs/stage3/fig4_curves.csv (route "discrete", D19), outputs/stage3/
final2026_statewide_weekly.csv, final2026_scores.csv and the Stage 2 season scores.
The precipitation panels of Figure 4 are not drawn (D20); the figure says why.

Writes outputs/figures/fig4_exposure_lag_response.{png,svg} and
outputs/figures/fig_2026_test.{png,svg}.
Usage: python src/stage3_figures_4_2026.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from stage3_style import (BLUE, GRID, INK, INK2, MP, MUTED, ORANGE, SLIDE, SURF, footnote, plt,
                          save, style, title_block)

OUT2 = MP / "outputs" / "stage2"
OUT3 = MP / "outputs" / "stage3"
FOLDS = MP / "outputs" / "folds"

FIG4_TITLE = "The main model links warm weeks to higher risk 1-2 months later"
FIG4_SUB = ("What SW learned from 2006-2025. These shapes did not make its predictions better "
            "than season alone (Figure 3)")
F26_TITLE = "Early 2026: weather added little to the season-only forecast"
F26_SUB = ("Weeks {w0}-{w1} only (June to August), before the usual statewide peak. "
           "{obs} cases observed; S predicted {s:.0f}, SW {sw:.0f}")


def fig4() -> None:
    c = pd.read_csv(OUT3 / "fig4_curves.csv")
    c = c[c["route"] == "discrete"]
    fig, axes = plt.subplots(2, 3, figsize=SLIDE, facecolor=SURF)
    fig.subplots_adjust(left=0.08, right=0.985, top=0.76, bottom=0.15, hspace=0.55, wspace=0.34)
    spec = [("Tm", "Temperature", "Weekly mean temperature (°C)", "°C"),
            ("Hm", "Humidity", "Specific humidity (g/kg)", "g/kg")]
    for j, (v, name, xlab, unit) in enumerate(spec):
        cu = c[(c["variable"] == v) & (c["kind"] == "cumulative lags 0-16")].sort_values("x")
        lg = c[(c["variable"] == v) & (c["kind"].str.startswith("lag-response"))].sort_values("lag")
        ref, hi = cu["reference"].iloc[0], lg["x"].iloc[0]
        ax = axes[0, j]
        ax.fill_between(cu["x"], cu["rr_lo"], cu["rr_hi"], color=BLUE, alpha=0.18, linewidth=0)
        ax.plot(cu["x"], cu["rr"], color=BLUE, linewidth=3)
        ax.axhline(1, color=INK, linewidth=1.5)
        ax.axvline(ref, color=MUTED, linewidth=1, linestyle="--")
        ax.set_yscale("log")
        ax.set_ylim(0.1, 10)
        ax.set_yticks([0.1, 0.3, 1, 3, 10])
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.yaxis.set_minor_formatter(plt.NullFormatter())
        style(ax)
        ax.set_title(f"{name}, all 17 weeks", loc="left", color=INK,
                     fontsize=15, fontweight="bold")
        ax.set_xlabel(xlab)
        ax.text(ref, 0.115, f" reference {ref:.1f} {unit}", color=INK2, fontsize=12, va="bottom")
        ax = axes[1, j]
        ax.fill_between(lg["lag"], lg["rr_lo"], lg["rr_hi"], color=BLUE, alpha=0.18, linewidth=0)
        ax.plot(lg["lag"], lg["rr"], color=BLUE, linewidth=3, marker="o", markersize=6,
                markeredgecolor=SURF, markeredgewidth=1.2)
        ax.axhline(1, color=INK, linewidth=1.5)
        style(ax)
        ax.set_xlim(0, 16)
        ax.set_xticks([0, 4, 8, 12, 16])
        ax.set_title(f"{name}: {hi:.1f} {unit} in one week", loc="left",
                     color=INK, fontsize=15, fontweight="bold")
        ax.set_xlabel("Weeks before the case week")
    axes[0, 0].set_ylabel("Rate ratio vs reference")
    axes[1, 0].set_ylabel("Rate ratio vs reference")
    for ax in axes[:, 2]:
        ax.axis("off")
    axes[0, 2].text(0.02, 0.98, "Precipitation: not shown", transform=axes[0, 2].transAxes,
                    va="top", ha="left", fontsize=16, fontweight="bold", color=INK)
    axes[0, 2].text(0.02, 0.80,
                    "A software issue in how the model\nstores the precipitation surface\n"
                    "(DEVIATIONS.md D20) means its\ncurve cannot be read reliably.\n"
                    "Temperature and humidity are\nnot affected.",
                    transform=axes[0, 2].transAxes, va="top", ha="left", fontsize=14,
                    color=INK2, linespacing=1.35)
    title_block(fig, FIG4_TITLE, FIG4_SUB)
    footnote(fig, "SW fitted on all 2006-2025 on-season weeks, other terms held fixed. Top: weather "
                  "held at a value at every lag 0-16, against the median (dashed line);\n"
                  "bottom: one week at the 90th percentile, other weeks at the median. Shading: "
                  "approximate 95% intervals. Rate ratio 1 = no change in predicted cases.")
    save(fig, "fig4_exposure_lag_response")


F26_ROWS = [("W", "Weather only (W)"), ("SW", "Season + weather (SW)"),
            ("SW_noT", "SW without temperature"), ("SW_noH", "SW without humidity"),
            ("SW_noP", "SW without precipitation")]


def fig_2026() -> None:
    sw = pd.read_csv(OUT3 / "final2026_statewide_weekly.csv")
    sc = pd.read_csv(OUT3 / "final2026_scores.csv").set_index("model")
    ls = pd.read_csv(OUT2 / "season_scores.csv").pivot(index="season", columns="model",
                                                        values="logscore")
    wk = (int(sw["week"].min()), int(sw["week"].max()))
    # extra context (D18, not pre-specified): held-out seasons re-scored over the same weeks
    same = []
    for m in ["S"] + [r[0] for r in F26_ROWS]:
        for y in range(2006, 2026):
            p = pd.read_csv(FOLDS / f"{m}_{y}.csv", usecols=["week", "logscore"])
            same.append({"model": m, "season": y,
                         "logscore": p.loc[p["week"].between(*wk), "logscore"].mean()})
    same = pd.DataFrame(same).pivot(index="season", columns="model", values="logscore")

    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.25], left=0.07, right=0.985, top=0.70,
                          bottom=0.16, wspace=0.62)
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
    ax.set_title("Statewide weekly cases, 2026", loc="left", color=INK, fontsize=16,
                 fontweight="bold")
    ax.legend(frameon=False, fontsize=13, loc="upper left")

    ax = fig.add_subplot(gs[1])
    ypos = np.arange(len(F26_ROWS))[::-1]
    full = ls.sub(ls["S"], axis=0)
    samew = same.sub(same["S"], axis=0)
    for y, (m, lab) in zip(ypos, F26_ROWS):
        ax.scatter(full[m], np.full(20, y + 0.13), s=40, color=MUTED, alpha=0.8, linewidths=0,
                   zorder=2)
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
    ax.set_title("Gain over S: 2026 vs past seasons", loc="left", color=INK,
                 fontsize=16, fontweight="bold")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="D", color=BLUE, linestyle="", markersize=12, label="2026"),
         Line2D([], [], marker="o", color=MUTED, linestyle="", markersize=7,
                label="20 held-out seasons"),
         Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=MUTED, linestyle="",
                markersize=7, label=f"same, weeks {wk[0]}-{wk[1]} only")]
    fig.legend(handles=h, frameon=False, fontsize=13, loc="upper left",
               bbox_to_anchor=(0.40, 0.865), ncol=3, handletextpad=0.3, columnspacing=1.2)
    title_block(fig, F26_TITLE, F26_SUB.format(
        w0=wk[0], w1=wk[1], obs=int(sc.loc["S", "observed_2026"]),
        s=sc.loc["S", "predicted_2026"], sw=sc.loc["SW", "predicted_2026"]))
    footnote(fig, "Six models refitted on all 2006-2025 seasons and scored once on 2026 weeks "
                  f"{wk[0]}-{wk[1]}; weeks 36-39, the last 4 in the CDPH file, were excluded "
                  "as incomplete.\nBands: 90% from 1,000 simulations. Hollow dots re-score the "
                  "held-out seasons over the same weeks as 2026 (extra context, not pre-specified).")
    save(fig, "fig_2026_test")


if __name__ == "__main__":
    fig4()
    fig_2026()
    print("wrote Figure 4 and the 2026 chart to outputs/figures/")
