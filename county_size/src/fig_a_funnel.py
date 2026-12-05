"""Figure A: funnel plot of county WNV incidence vs. population, 2006-2025.

One point per county. y = total cases / total person-years x 100,000 (average annual
incidence). x = average population (log scale). Horizontal line = statewide pooled
average. Funnel = exact Poisson 95% and 99.8% limits around the state average, given
each county's person-years.

Outputs
  county_size/figures/fig_a_funnel.png / .svg
  county_size/tables/funnel_counties.csv    every county, its limits and position

Run from anywhere:  python county_size/src/fig_a_funnel.py
"""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

import common as C

X_MIN, X_MAX = 700, 1.6e7
Y_MAX = 17.5
Y_TICKS = [0, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16]
N_TOP_CASES = 11


Y_SHIFT = 0.1  # y-axis position = log10(rate + 0.1)


def low_end_scale(ax, y_max=Y_MAX, ticks=Y_TICKS):
    """Y-axis stretched at the low end: position = log10(rate + 0.1). Like a log axis it
    gives low rates room, but unlike a log axis it can still show 0. Ticks are labeled
    in ordinary units (cases per 100,000 per year)."""
    fwd = lambda y: np.log10(np.clip(y, -0.09, None) + Y_SHIFT)
    inv = lambda y: 10 ** y - Y_SHIFT
    ax.set_yscale("function", functions=(fwd, inv))
    ax.set_ylim(-0.012, y_max)
    ax.set_yticks(ticks)
    ax.set_yticklabels([f"{v:g}" for v in ticks])


def x_axis(ax, short=False):
    ax.set_xscale("log")
    ax.set_xlim(X_MIN, X_MAX)
    ticks = [1e3, 1e4, 1e5, 1e6, 1e7]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["1k", "10k", "100k", "1M", "10M"] if short else
                       ["1,000", "10,000", "100,000", "1 million", "10 million"])
    ax.minorticks_off()


def draw_funnel(ax, t, curves, rate, label_counties=(), cutoff_label=True,
                point_size=62, label_fontsize=C.FS["label"], short_x=False):
    """Draw limits, reference lines and county points on `ax`. Returns unplaced labels."""
    state = rate * 1e5
    # Funnel limits: 99.8% solid, 95% dashed, same gray.
    for name, ls, lw in (("95%", (0, (4, 3)), 1.1), ("99.8%", "-", 1.1)):
        for side in ("lo", "hi"):
            ax.plot(curves["pop"], curves[f"{side}_{name}"], color=C.LIMIT_COLOR,
                    ls=ls, lw=lw, zorder=2)
    ax.axhline(state, color=C.STATE_LINE, lw=1.8, zorder=3)
    ax.axvline(C.CUTOFF, color=C.REF, lw=1.2, ls=(0, (5, 4)), zorder=1)
    if cutoff_label:
        ax.annotate("250,000 cutoff", xy=(C.CUTOFF, 1), xycoords=("data", "axes fraction"),
                    xytext=(5, -4), textcoords="offset points", ha="left", va="top",
                    fontsize=C.FS["note"], color=C.TEXT_MUTED)

    for g in C.GROUPS:
        d = t[t["size_group"] == g]
        ax.scatter(d["mean_population"], d["incidence"], s=point_size,
                   color=C.GROUP_COLOR[g], edgecolor="white", linewidth=0.9,
                   zorder=4, clip_on=False)

    C.style_axes(ax)
    x_axis(ax, short=short_x)
    low_end_scale(ax)

    lab = t[t["county"].isin(label_counties)].copy()
    # Place the hardest labels first: points far from the state line, then the rest.
    lab["prio"] = -np.abs(np.log((lab["total_cases"] + 0.5) / lab["expected"]))
    lab = lab.sort_values("prio")
    items = list(zip(lab["mean_population"], lab["incidence"], lab["county"]))
    avoid = t[["mean_population", "incidence"]].to_numpy()
    return C.place_labels(ax, items, fontsize=label_fontsize, avoid_xy=avoid)


def legend_handles(rate, counts):
    state = rate * 1e5
    h = [Line2D([], [], marker="o", ls="", ms=9, mfc=C.GROUP_COLOR[g], mec="white",
                label=f"{C.GROUP_LABEL[g]} ({counts[g]})") for g in C.GROUPS]
    h += [Line2D([], [], color=C.STATE_LINE, lw=1.8, label=f"State average ({state:.2f})"),
          Line2D([], [], color=C.LIMIT_COLOR, lw=1.1, ls=(0, (4, 3)), label="95% limits"),
          Line2D([], [], color=C.LIMIT_COLOR, lw=1.1, label="99.8% limits")]
    return h


def label_set(t):
    outside = t["position"].isin(["above 99.8%", "below 99.8%"])
    top = t.nlargest(N_TOP_CASES, "total_cases")["county"]
    return sorted(set(t.loc[outside, "county"]) | set(top))


def main():
    t = C.funnel_table(C.load_definitions())
    rate = C.state_rate(t)
    curves = C.funnel_curves(rate, X_MIN, X_MAX)
    counts = t["size_group"].value_counts().to_dict()

    # Check: drawn limits agree with exact one-sided tail probabilities.
    above, below = t["position"] == "above 99.8%", t["position"] == "below 99.8%"
    exact_above, exact_below = t["p_as_high"] < 0.001, t["p_as_low"] < 0.001
    if (above != exact_above).any() or (below != exact_below).any():
        diff = t.loc[(above != exact_above) | (below != exact_below), "county"].tolist()
        print(f"NOTE: drawn limit and exact tail test disagree for {diff}")

    W, H = 13.33, 7.5
    fig = plt.figure(figsize=(W, H))
    top = C.header(
        fig,
        "WNV incidence by county population, California, 2006–2025",
        "Each dot is one county's average yearly cases per 100,000. Counties above the "
        "funnel have more cases than chance alone would explain; counties below have "
        "fewer. The funnel is narrow for big counties because their rates rest on many "
        "more people.")
    leg_h = 0.45
    fig.legend(handles=legend_handles(rate, counts), loc="upper left", ncol=5,
               frameon=False, fontsize=C.FS["legend"] - 1, handlelength=1.8,
               columnspacing=1.4, bbox_to_anchor=(0.45 / W, 1 - (top + 0.12) / H))
    left, right, bottom = 1.15, 0.45, 1.0
    ax_top = top + 0.12 + leg_h + 0.1
    ax = fig.add_axes((left / W, bottom / H, (W - left - right) / W, (H - ax_top - bottom) / H))
    failed = draw_funnel(ax, t, curves, rate, label_set(t))
    ax.set_xlabel("Average population, 2006–2025 (log scale)", fontsize=C.FS["axis"],
                  labelpad=8)
    ax.set_ylabel("Cases per 100,000 per year\n(stretched at the low end)", fontsize=C.FS["axis"],
                  labelpad=8)
    C.source_line(fig)
    if failed:
        print(f"WARNING: could not place labels for {failed}")
    C.save(fig, "fig_a_funnel")

    cols = ["county", "size_group", "region", "mean_population", "person_years",
            "total_cases", "expected", "incidence", "lo_95%", "hi_95%", "lo_99.8%",
            "hi_99.8%", "position", "p_as_high", "p_as_low"]
    C.save_table(t[cols].sort_values(["size_group", "incidence"], ascending=[True, False]),
                 "funnel_counties.csv")
    print(t.groupby(["size_group", "position"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
