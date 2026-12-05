"""Figure B: heatmap of annual WNV incidence, county x year, 2006-2025.

Rows = 58 counties: Large counties on top, then Small, each block ordered from highest
to lowest average annual incidence (total cases / total person-years). Columns = MMWR
years. Fill = that year's cases per 100,000. County-years with 0 cases are light gray.
Colors step up in bands that roughly double, with a top band of 20+, so the few very
high small-county rates do not wash out the rest. A narrow strip beside the county
names shows each county's region.

Outputs
  county_size/figures/fig_b_heatmap.png / .svg
  county_size/tables/heatmap_county_year.csv        county x year cases and incidence
  county_size/tables/small_county_spike_shares.csv  each small county's share of
                                                     small-county cases in the spike years

Run from anywhere:  python county_size/src/fig_b_heatmap.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

import common as C

YEARS = list(range(C.YEARS[0], C.YEARS[1] + 1))
SPIKE_YEARS = [2006, 2013, 2014, 2015, 2016, 2023]

# Bands for non-zero incidence (cases per 100,000 in the year). Each roughly doubles.
EDGES = [0, 0.5, 1, 2, 5, 10, 20, np.inf]
BAND_LABELS = ["under 0.5", "0.5–1", "1–2", "2–5", "5–10", "10–20", "20+"]
# One-hue purple ramp (no blue or orange, which mean Large / Small elsewhere). The
# lightest step is clearly darker and more colored than the zero gray.
RAMP = ["#d9c2ef", "#bf9be3", "#a273d3", "#8450bf", "#6834a6", "#4c1e86", "#300c5c"]
ZERO = "#efeeeb"


def row_order(t: pd.DataFrame) -> dict:
    """Large then Small; within each, highest average incidence first (ties: bigger
    county first)."""
    out = {}
    for g in C.GROUPS:
        d = t[t["size_group"] == g].sort_values(
            ["pooled_incidence_per100k_yr", "mean_population"], ascending=[False, False])
        out[g] = d["county"].tolist()
    return out


def draw_block(ax, cy, counties, t, first: bool):
    mat = (cy.pivot(index="county", columns="mmwr_year", values="incidence")
             .reindex(index=counties, columns=YEARS))
    cases = (cy.pivot(index="county", columns="mmwr_year", values="cases")
               .reindex(index=counties, columns=YEARS))
    n = len(counties)

    # Zero cells first (gray), then non-zero cells by band.
    zero = np.where(cases.to_numpy() == 0, 1.0, np.nan)
    ax.pcolormesh(np.arange(len(YEARS) + 1), np.arange(n + 1), zero,
                  cmap=ListedColormap([ZERO]), edgecolor="white", linewidth=1.2)
    vals = np.where(cases.to_numpy() > 0, mat.to_numpy(), np.nan)
    ax.pcolormesh(np.arange(len(YEARS) + 1), np.arange(n + 1), vals,
                  cmap=ListedColormap(RAMP), norm=BoundaryNorm(EDGES[:-1] + [1e9], len(RAMP)),
                  edgecolor="white", linewidth=1.2)

    # Region strip just left of the cells.
    tt = t.set_index("county")
    for i, c in enumerate(counties):
        ax.add_patch(plt.Rectangle((-0.95, i + 0.08), 0.65, 0.84,
                                   color=C.REGION_COLOR[tt.loc[c, "region"]],
                                   clip_on=False, lw=0))
    # County names left of the strip.
    for i, c in enumerate(counties):
        ax.text(-1.15, i + 0.5, c, ha="right", va="center", fontsize=10, color=C.TEXT)
    # 20-year average on the right.
    for i, c in enumerate(counties):
        v = tt.loc[c, "pooled_incidence_per100k_yr"]
        ax.text(len(YEARS) + 0.25, i + 0.5, f"{v:.2f}", ha="left", va="center",
                fontsize=10, color=C.TEXT_MUTED)

    ax.set_xlim(0, len(YEARS))
    ax.set_ylim(n, 0)
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0, labelsize=10.5, colors=C.TEXT_MUTED)
    ax.set_xticks(np.arange(len(YEARS)) + 0.5)
    ax.set_xticklabels([str(y) for y in YEARS])
    if first:
        ax.xaxis.tick_top()
        ax.text(len(YEARS) + 0.25, -0.9, "20-yr\naverage", ha="left", va="bottom",
                fontsize=9.5, color=C.TEXT_MUTED, linespacing=1.1)
    else:
        ax.set_xticklabels([])


def spike_shares(cy: pd.DataFrame) -> pd.DataFrame:
    s = cy[(cy["size_group"] == C.SMALL) & cy["mmwr_year"].isin(SPIKE_YEARS)]
    tot = s.groupby("mmwr_year").agg(small_cases=("cases", "sum"),
                                     small_pop=("population", "sum"))
    tot["small_incidence"] = tot["small_cases"] / tot["small_pop"] * 1e5
    s = s[s["cases"] > 0].merge(tot, left_on="mmwr_year", right_index=True)
    s["share_of_small_cases"] = s["cases"] / s["small_cases"]
    s = s.sort_values(["mmwr_year", "cases"], ascending=[True, False])
    return s[["mmwr_year", "county", "region", "cases", "population", "incidence",
              "share_of_small_cases", "small_cases", "small_incidence"]]


def main():
    t = C.load_definitions()
    cy = C.load_county_years()
    order = row_order(t)
    grp = t.groupby("size_group").agg(n=("county", "size"), cases=("total_cases", "sum"),
                                      py=("person_years", "sum"))
    grp["rate"] = grp["cases"] / grp["py"] * 1e5

    W, H = 13.33, 11.5
    fig = plt.figure(figsize=(W, H))
    top = C.header(
        fig,
        "Yearly WNV incidence in every California county, 2006–2025",
        "Each row is a county and each column a year; darker = more cases per 100,000 "
        "that year, gray = no cases. Large counties are on top, then small counties, "
        "each from highest to lowest 20-year average. The color bands roughly double and "
        "the top band is 20+, so a few extreme small-county years don't wash out the rest.")

    # Legends at the top: incidence bands, then regions.
    y_leg = top + 0.1
    band_handles = [Patch(color=ZERO, label="0 cases")] + \
                   [Patch(color=c, label=l) for c, l in zip(RAMP, BAND_LABELS)]
    leg1 = fig.legend(handles=band_handles, loc="upper left", ncol=8, frameon=False,
                      fontsize=C.FS["legend"] - 1.5, handlelength=1.1, columnspacing=0.8,
                      handletextpad=0.5,
                      title="Cases per 100,000 that year", title_fontsize=C.FS["legend"] - 1.5,
                      alignment="left", bbox_to_anchor=(0.45 / W, 1 - y_leg / H))
    fig.add_artist(leg1)
    fig.canvas.draw()
    leg1_right = leg1.get_window_extent().x1 / fig.dpi   # inches from the left edge
    reg_handles = [Patch(color=C.REGION_COLOR[r], label=r) for r in C.REGION_ORDER]
    fig.legend(handles=reg_handles, loc="upper left", ncol=3, frameon=False,
               fontsize=C.FS["legend"] - 1.5, handlelength=1.1, columnspacing=0.8,
               handletextpad=0.5, title="Region (strip by the names; Snyder et al. 2020)",
               title_fontsize=C.FS["legend"] - 1.5, alignment="left",
               bbox_to_anchor=((leg1_right + 0.35) / W, 1 - y_leg / H))

    # Two stacked blocks with a gap and group heading between them.
    left, right = 2.15, 0.95
    blocks_top = y_leg + 0.8                  # one legend row
    bottom = 0.55
    head_h, gap, years_h = 0.34, 0.22, 0.3    # group heading, divider gap, year labels
    usable = H - blocks_top - bottom - 2 * head_h - gap - years_h
    row_h = usable / 58
    y = H - blocks_top
    for i, g in enumerate(C.GROUPS):
        y -= head_h
        fig.text(0.45 / W, (y + 0.07) / H,
                 f"{C.GROUP_LABEL[g]}  ·  {grp.loc[g, 'n']} counties  ·  "
                 f"pooled {grp.loc[g, 'rate']:.2f} per 100,000 per year",
                 ha="left", va="bottom", fontsize=C.FS["legend"] - 0.5, fontweight="bold",
                 color=C.GROUP_COLOR[g])
        if i == 0:
            y -= years_h                      # year labels sit under the first heading
        n = len(order[g])
        hgt = n * row_h
        ax = fig.add_axes((left / W, (y - hgt) / H, (W - left - right) / W, hgt / H))
        draw_block(ax, cy, order[g], t, first=(i == 0))
        y -= hgt
        if i == 0:
            # Divider between the groups.
            y -= gap / 2
            fig.add_artist(plt.Line2D([0.45 / W, 1 - 0.45 / W], [y / H, y / H],
                                      color=C.TEXT_MUTED, lw=1.0))
            y -= gap / 2
    C.source_line(fig, bottom_in=0.18)
    C.save(fig, "fig_b_heatmap")

    C.save_table(cy.sort_values(["size_group", "county", "mmwr_year"]),
                 "heatmap_county_year.csv")
    shares = spike_shares(cy)
    C.save_table(shares, "small_county_spike_shares.csv")
    for yr, d in shares.groupby("mmwr_year"):
        top3 = ", ".join(f"{r.county} {r.cases} ({r.share_of_small_cases:.0%})"
                         for r in d.head(4).itertuples())
        print(f"{yr}: small cases {d['small_cases'].iloc[0]}, "
              f"rate {d['small_incidence'].iloc[0]:.2f} -> {top3}")


if __name__ == "__main__":
    main()
