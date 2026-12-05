"""Figure C: does the large/small gap hold within regions?

C1 (fig_c1_region_bars): pooled annual incidence 2006-2025 for each size group x region
   (6 bars), labeled with the rate, number of counties and total cases. A cell with 0 or
   1 counties is shown hatched and flagged, not hidden.
C2 (fig_c2_region_funnels): the Figure A funnel, one panel per region, with the same
   axes and the same statewide limits in every panel.

Outputs
  county_size/figures/fig_c1_region_bars.png / .svg
  county_size/figures/fig_c2_region_funnels.png / .svg
  county_size/tables/region_size_cells.csv        the 6 cells
  county_size/tables/region_standardized.csv      size-group rates with the region mix
                                                  held fixed (see REPORT.md)

Run from anywhere:  python county_size/src/fig_c_regions.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import common as C
import fig_a_funnel as A

FEW = 1  # cells with this many counties or fewer are flagged


def cells(t: pd.DataFrame) -> pd.DataFrame:
    full = pd.MultiIndex.from_product([C.GROUPS, C.REGION_ORDER],
                                      names=["size_group", "region"])
    g = (t.groupby(["size_group", "region"])
          .agg(n_counties=("county", "size"), total_cases=("total_cases", "sum"),
               person_years=("person_years", "sum"),
               counties=("county", lambda s: ", ".join(sorted(s))))
          .reindex(full))
    g["n_counties"] = g["n_counties"].fillna(0).astype(int)
    g["total_cases"] = g["total_cases"].fillna(0).astype(int)
    g["rate"] = g["total_cases"] / g["person_years"] * 1e5
    return g.reset_index()


def standardized(c: pd.DataFrame) -> pd.DataFrame:
    """Each group's rate if it had the OTHER group's mix of regions (person-years), i.e.
    a weighted average of its region rates using the other group's weights."""
    r = c.pivot(index="region", columns="size_group", values="rate")
    w = c.pivot(index="region", columns="size_group", values="person_years")
    crude = c.groupby("size_group").apply(
        lambda d: d["total_cases"].sum() / d["person_years"].sum() * 1e5, include_groups=False)
    rows = []
    for mix in C.GROUPS:
        wt = w[mix] / w[mix].sum()
        rows.append({"region_mix_of": mix,
                     "large_rate": (r[C.LARGE] * wt).sum(),
                     "small_rate": (r[C.SMALL] * wt).sum()})
    out = pd.DataFrame(rows)
    out["small_to_large_ratio"] = out["small_rate"] / out["large_rate"]
    out.loc[len(out)] = {"region_mix_of": "own (crude)", "large_rate": crude[C.LARGE],
                         "small_rate": crude[C.SMALL],
                         "small_to_large_ratio": crude[C.SMALL] / crude[C.LARGE]}
    return out


# ---------------------------------------------------------------------------
# C1: bars
# ---------------------------------------------------------------------------
def plot_bars(c: pd.DataFrame, state: float):
    W, H = 13.33, 7.5
    fig = plt.figure(figsize=(W, H))
    top = C.header(
        fig,
        "WNV incidence by county size within each region, California, 2006–2025",
        "Average yearly cases per 100,000, with each group's counties pooled together. "
        "In the Central Valley and in Other California, small counties have 2 to 2.5 "
        "times the rate of large ones. Southern California has only one small county, so its "
        "bar is one county's rate, not a group average.")
    handles = [Patch(color=C.GROUP_COLOR[g], label=C.GROUP_LABEL[g]) for g in C.GROUPS]
    handles += [Line2D([], [], color=C.STATE_LINE, lw=1.4, ls=(0, (4, 3)),
                       label=f"State average ({state:.2f})")]
    fig.legend(handles=handles, loc="upper left", ncol=3, frameon=False,
               fontsize=C.FS["legend"], handlelength=1.6, columnspacing=1.6,
               bbox_to_anchor=(0.45 / W, 1 - (top + 0.12) / H))
    left, right, bottom = 1.25, 0.45, 2.2
    ax_top = top + 0.12 + 0.5
    ax = fig.add_axes((left / W, bottom / H, (W - left - right) / W, (H - ax_top - bottom) / H))

    width, gap = 0.36, 0.04
    ymax = c["rate"].max() * 1.18
    for i, region in enumerate(C.REGION_ORDER):
        for j, g in enumerate(C.GROUPS):
            row = c[(c["region"] == region) & (c["size_group"] == g)].iloc[0]
            x = i + (j - 0.5) * (width + gap)
            n = row["n_counties"]
            few = n <= FEW
            val = 0 if np.isnan(row["rate"]) else row["rate"]
            if few:
                # Flag: lighter fill, hatched, outlined in the group color.
                ax.bar(x, val, width, color="white", edgecolor=C.GROUP_COLOR[g],
                       hatch="///", linewidth=1.6, zorder=3)
            else:
                ax.bar(x, val, width, color=C.GROUP_COLOR[g], linewidth=0, zorder=3)
            txt_rate = "no counties" if n == 0 else f"{val:.2f}"
            backing = dict(facecolor="white", edgecolor="none", pad=1.5)
            ax.text(x, val + ymax * 0.015, txt_rate, ha="center", va="bottom",
                    fontsize=C.FS["legend"] + 1, fontweight="bold", color=C.TEXT, zorder=5,
                    bbox=backing)
            # Counties and cases under the bar, above the region name. A cell with 0 or
            # 1 counties gets a bold, group-colored flag instead.
            if few:
                detail = (f"Only 1 county\n({row['counties']})\n{row['total_cases']:,} cases"
                          if n == 1 else "No counties")
                style = dict(fontweight="bold", color=C.GROUP_COLOR[g])
            else:
                detail = f"{n} counties\n{row['total_cases']:,} cases"
                style = dict(color=C.TEXT_MUTED)
            ax.text(x, -ymax * 0.025, detail, ha="center", va="top", linespacing=1.3,
                    fontsize=C.FS["note"], zorder=5, **style)

    ax.axhline(state, color=C.STATE_LINE, lw=1.4, ls=(0, (4, 3)), zorder=4)
    C.style_axes(ax)
    ax.set_ylim(0, ymax)
    ax.set_xlim(-0.6, len(C.REGION_ORDER) - 0.4)
    ax.set_xticks(range(len(C.REGION_ORDER)))
    labels = []
    for region in C.REGION_ORDER:
        d = c[c["region"] == region].set_index("size_group")
        ratio = d.loc[C.SMALL, "rate"] / d.loc[C.LARGE, "rate"]
        n_small = d.loc[C.SMALL, "n_counties"]
        note = " (1 county)" if n_small <= FEW else ""
        labels.append(f"{region}\nsmall ÷ large = {ratio:.1f}×{note}")
    ax.set_xticklabels(labels, fontsize=C.FS["axis"], color=C.TEXT, linespacing=1.5)
    ax.tick_params(axis="x", pad=72)
    ax.set_ylabel("Cases per 100,000 per year", fontsize=C.FS["axis"], labelpad=8)
    C.source_line(fig)
    C.save(fig, "fig_c1_region_bars")


# ---------------------------------------------------------------------------
# C2: funnel by region
# ---------------------------------------------------------------------------
def plot_funnels(t: pd.DataFrame, rate: float, curves: pd.DataFrame, c: pd.DataFrame):
    W, H = 13.33, 7.5
    fig = plt.figure(figsize=(W, H))
    top = C.header(
        fig,
        "County WNV incidence vs. population, by region, 2006–2025",
        "Same funnel as Figure A, split by region: same axes and the same statewide "
        "limits in every panel. Counties above the funnel have more cases than chance "
        "alone would explain. Nearly all of them are in the Central Valley, both large "
        "and small.")
    counts = t["size_group"].value_counts().to_dict()
    fig.legend(handles=A.legend_handles(rate, counts), loc="upper left", ncol=5,
               frameon=False, fontsize=C.FS["legend"] - 1.5, handlelength=1.6,
               columnspacing=1.2, bbox_to_anchor=(0.45 / W, 1 - (top + 0.12) / H))
    left, right, bottom, wgap = 1.15, 0.45, 1.05, 0.35
    ax_top = top + 0.12 + 0.45 + 1.0          # legend + panel titles
    pw = (W - left - right - 2 * wgap) / 3
    ph = H - ax_top - bottom
    axes = []
    for i, region in enumerate(C.REGION_ORDER):
        ax = fig.add_axes(((left + i * (pw + wgap)) / W, bottom / H, pw / W, ph / H),
                          sharey=axes[0] if axes else None)
        axes.append(ax)
        d = t[t["region"] == region]
        A.draw_funnel(ax, d, curves, rate, label_counties=(), cutoff_label=(i == 0),
                      point_size=48, short_x=True)
        if i:
            ax.tick_params(axis="y", labelleft=False)
        nL = int((d["size_group"] == C.LARGE).sum())
        nS = int((d["size_group"] == C.SMALL).sum())
        ax.set_title(region, loc="left", fontsize=C.FS["axis"] + 1, fontweight="bold",
                     color=C.TEXT, pad=48)
        ab = d["position"].eq("above 99.8%").groupby(d["size_group"]).sum()
        be = d["position"].eq("below 99.8%").groupby(d["size_group"]).sum()
        sub = (f"{nL} large, {nS} small counties\n"
               f"Above funnel: {ab.get(C.LARGE, 0)} large, {ab.get(C.SMALL, 0)} small · "
               f"below: {be.get(C.LARGE, 0)} large, {be.get(C.SMALL, 0)} small")
        ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 10),
                    textcoords="offset points", fontsize=C.FS["note"] - 0.5,
                    color=C.TEXT_MUTED, ha="left", va="bottom", linespacing=1.3)
        # Flag cells with 0 or 1 counties.
        for g in C.GROUPS:
            dg = d[d["size_group"] == g]
            if len(dg) == 1:
                r = dg.iloc[0]
                ax.annotate(f"{r['county']}: only\n{g.lower()} county here",
                            xy=(r["mean_population"], r["incidence"]), xytext=(-12, 34),
                            textcoords="offset points", ha="right", va="bottom",
                            fontsize=C.FS["note"] - 0.5, fontweight="bold",
                            color=C.GROUP_COLOR[g],
                            arrowprops=dict(arrowstyle="-", color=C.GROUP_COLOR[g], lw=0.9,
                                            shrinkA=0, shrinkB=5))
            elif len(dg) == 0:
                ax.text(0.02, 0.02, f"No {g.lower()} counties in this region",
                        transform=ax.transAxes, fontsize=C.FS["note"],
                        color=C.GROUP_COLOR[g], fontweight="bold")
    axes[0].set_ylabel("Cases per 100,000 per year\n(stretched at the low end)",
                       fontsize=C.FS["axis"], labelpad=8)
    fig.text((left + 1.5 * pw + wgap) / W, 0.5 / H,
             "Average population, 2006–2025 (log scale)", ha="center", va="center",
             fontsize=C.FS["axis"], color=C.TEXT_MUTED)
    C.source_line(fig, bottom_in=0.15)
    C.save(fig, "fig_c2_region_funnels")


def main():
    t = C.funnel_table(C.load_definitions())
    rate = C.state_rate(t)
    c = cells(t)
    plot_bars(c, rate * 1e5)
    plot_funnels(t, rate, C.funnel_curves(rate, A.X_MIN, A.X_MAX), c)
    C.save_table(c, "region_size_cells.csv")
    s = standardized(c)
    C.save_table(s, "region_standardized.csv")
    print(c[["size_group", "region", "n_counties", "total_cases", "rate"]].to_string(index=False))
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
