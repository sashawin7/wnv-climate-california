"""Corrected run (v2): descriptive Figure 5, weekly statewide correlation vs S (DEVIATIONS.md D22).

NOT pre-specified; descriptive only. Requested by the plan author after the results were seen.
Reads existing held-out predictions only; nothing is refitted, and no score, decision rule
(R1-R4) or check (C1-C7) is changed or used.

Inputs (read only):
  - outputs/stage2_v2/season_scores.csv: mean log score per county-week, per model x season
    (corrected run; S is the original S, which has no lag matrix and was not refitted, D21)
  - held-out county-week predictions: outputs/folds_v2/<model>_<season>.csv for the weather
    models, outputs/folds/S_<season>.csv for S (the same folders the corrected run used)

Outputs:
  - outputs/figure5_v2/fig5_season_scores.csv  model, season, observed_season_total,
        mean_logscore, weekly_statewide_corr
  - outputs/figure5_v2/fig5_summary.csv        per model: mean log score across seasons,
        median / min / max weekly statewide correlation
  - outputs/figures_v2/fig5b_slide.{png,svg}           slide: SW vs S, one dot per season
  - outputs/figures_v2/fig5_absolute_scores.{png,svg}  paper/backup: (A) SW vs S, (B) W vs S
  - outputs/figure5_v2/MANIFEST.txt                    SHA-256 of every file above, plus the
        first version's figures (fig5*_v1.*, kept unchanged, not regenerated) if present

The weekly statewide correlation is a new descriptive metric: for each model and held-out
season, predicted means and observed cases are summed over the 58 counties for each of weeks
22-44 (23 weeks), and the Pearson correlation between the two weekly series is computed.
The figures read it back from fig5_season_scores.csv.

Counting rule (D22 redesign): a season counts as "higher" only if the weather model's
correlation is above S's AND the two differ when rounded to 2 decimals; seasons equal to
2 decimals are counted separately as ties.

Usage: python src/v2_figure5.py
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import stage3_style
from stage3_style import INK, INK2, MP, MUTED, SLIDE, SURF, footnote, plt, save, style

O = MP / "outputs"
FOLDS_ORIG, FOLDS = O / "folds", O / "folds_v2"
OUT2 = O / "stage2_v2"
OUT = O / "figure5_v2"
FIGDIR = O / "figures_v2"
stage3_style.FIGDIR = FIGDIR          # save() writes here
REUSED = {"S"}                        # no lag matrix: original folds (D21)
MODELS = ["S", "W", "SW", "SW_noT", "SW_noH", "SW_noP"]
SEASONS = list(range(2006, 2026))
WEEKS = list(range(22, 45))
N_COUNTIES = 58

TITLE = "Adding weather doesn't consistently improve the predicted season shape"
NOTE = ("Each dot = one held-out season; correlation of predicted vs observed statewide weekly "
        "cases, weeks 22-44. Not pre-specified; descriptive only (D22).")
LABEL = {"S": "Season only (S)", "SW": "Season + weather (SW)", "W": "Weather only (W)"}
AREA = {"SW": ("weather helped", "weather hurt"), "W": ("W higher than S", "W lower than S")}
DOT = INK2                            # one neutral dot colour


def fold(model: str, season: int) -> pd.DataFrame:
    base = FOLDS_ORIG if model in REUSED else FOLDS
    return pd.read_csv(base / f"{model}_{season}.csv")


# ------------------------------------------------------------------ data
def compute() -> None:
    sc = pd.read_csv(OUT2 / "season_scores.csv").set_index(["model", "season"])
    rows = []
    for m in MODELS:
        for y in SEASONS:
            p = fold(m, y)
            assert len(p) == N_COUNTIES * len(WEEKS) and p["county"].nunique() == N_COUNTIES
            assert sorted(p["week"].unique()) == WEEKS and (p["season"] == y).all()
            w = p.groupby("week")[["mu", "observed"]].sum().reindex(WEEKS)
            r = np.corrcoef(w["mu"], w["observed"])[0, 1]
            s = sc.loc[(m, y)]
            # season_scores.csv is the mean of the same fold file's county-week log scores
            assert np.isclose(s["logscore"], p["logscore"].mean(), rtol=0, atol=1e-12)
            assert int(s["observed"]) == int(p["observed"].sum())
            rows.append({"model": m, "season": y, "observed_season_total": int(s["observed"]),
                         "mean_logscore": s["logscore"], "weekly_statewide_corr": r})
    t = pd.DataFrame(rows)
    # the observed series must be identical across models (same held-out data)
    assert t.groupby("season")["observed_season_total"].nunique().eq(1).all()
    summ = (t.groupby("model", sort=False)
             .agg(mean_logscore=("mean_logscore", "mean"),
                  median_corr=("weekly_statewide_corr", "median"),
                  min_corr=("weekly_statewide_corr", "min"),
                  max_corr=("weekly_statewide_corr", "max"),
                  seasons=("season", "nunique"))
             .reindex(MODELS).reset_index())
    assert (summ["seasons"] == len(SEASONS)).all()
    summ = summ.drop(columns="seasons")
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT / "fig5_season_scores.csv", index=False)
    summ.to_csv(OUT / "fig5_summary.csv", index=False)


def load_corr() -> pd.DataFrame:
    """Weekly statewide correlation, one row per season, one column per model (from the CSV)."""
    t = pd.read_csv(OUT / "fig5_season_scores.csv")
    c = t.pivot(index="season", columns="model", values="weekly_statewide_corr")
    assert list(c.index) == SEASONS and c.notna().all().all()
    return c


def compare(c: pd.DataFrame, m: str) -> dict:
    tie = c[m].round(2) == c["S"].round(2)
    higher = (c[m] > c["S"]) & ~tie
    return {"model": m, "higher": int(higher.sum()), "ties": int(tie.sum()),
            "lower": int((~higher & ~tie).sum()), "tie_seasons": list(c.index[tie]),
            "median_S": c["S"].median(), "median_m": c[m].median()}


def counts_text(k: dict, lead: str) -> str:
    tie = f" ({k['ties']} equal to 2 decimals)" if k["ties"] else ""
    return f"{lead} {k['higher']} of {len(SEASONS)} seasons{tie}"


def axis_range(c: pd.DataFrame) -> tuple[float, float]:
    """One range for every axis: from the data, in steps of 0.05, ending at 1."""
    v = c[["S", "SW", "W"]].to_numpy()
    return np.floor((v.min() - 0.02) * 20) / 20, 1.0


# ------------------------------------------------------------------ year labels
def place_labels(ax, x, y, labels, fontsize: float) -> None:
    """Year labels without overlaps (adjustText is not installed). Each label has candidate
    spots around its own dot; the spots are chosen jointly (repeated passes, each label moved
    to its best spot given the others) to avoid other labels, other dots and the axes edge,
    with a strong penalty if a label would sit nearer another dot than its own. A thin
    leader line is drawn when a label had to move away from its dot."""
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    pts = ax.transData.transform(np.column_stack([x, y]))
    n = len(pts)
    r_dot = 0.07 * fig.dpi                                   # ~ dot radius + ring, in px
    pad = 0.06 * fig.dpi
    axbb = ax.get_window_extent(rend)
    texts, cands = [], []
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
    for i in range(n):
        t = ax.text(0, 0, labels[i], fontsize=fontsize, color=INK2, ha="center", va="center",
                    zorder=4)
        bb = t.get_window_extent(rend)
        w, h = bb.width + 4, bb.height + 2
        px, py = pts[i]
        cs = []
        for rad in (1.0, 1.5, 2.1):
            for dx, dy in dirs:
                gx = (r_dot + 3) * rad + w / 2 if dx else 0
                gy = (r_dot + 1) * rad + h / 2 if dy else 0
                cx, cy = px + dx * gx, py + dy * gy
                cs.append((cx, cy, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), rad))
        texts.append(t)
        cands.append(cs)

    def overlap(a, b):
        return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))

    def cost(i, c, boxes):
        cx, cy, box, rad = c
        if not (box[0] >= axbb.x0 and box[2] <= axbb.x1 and box[1] >= axbb.y0 and box[3] <= axbb.y1):
            return 1e12
        k = 50 * sum(overlap(box, boxes[j]) for j in range(n) if j != i and boxes[j] is not None)
        for j, (qx, qy) in enumerate(pts):
            d = (qx - r_dot - (pad if j != i else 0), qy - r_dot - (pad if j != i else 0),
                 qx + r_dot + (pad if j != i else 0), qy + r_dot + (pad if j != i else 0))
            k += (5 if j != i else 1) * overlap(box, d)
        dist = np.hypot(*(pts - (cx, cy)).T)                 # label centre to every dot
        if np.argmin(dist) != i:
            k += 2e4                                         # nearer another dot: ambiguous
        return k + 3 * dist[i]

    choice = [0] * n
    boxes = [None] * n
    for _ in range(12):                                      # repeated passes until stable
        changed = False
        for i in range(n):
            best = min(range(len(cands[i])), key=lambda c: cost(i, cands[i][c], boxes))
            changed |= best != choice[i] or boxes[i] is None
            choice[i] = best
            boxes[i] = cands[i][best][2]
        if not changed:
            break
    for i in range(n):
        cx, cy, box, rad = cands[i][choice[i]]
        t = texts[i]
        t.set_position(ax.transData.inverted().transform((cx, cy)))
        if rad > 1.0:                                        # leader line to the label's edge
            ex = np.clip(pts[i][0], box[0], box[2])
            ey = np.clip(pts[i][1], box[1], box[3])
            (lx, ly), (dx_, dy_) = ax.transData.inverted().transform([(ex, ey), pts[i]])
            ax.plot([dx_, lx], [dy_, ly], color=INK2, linewidth=0.8, zorder=2)


# ------------------------------------------------------------------ one scatter panel
def scatter(ax, c: pd.DataFrame, m: str, lim: tuple[float, float], label_size: float) -> None:
    lo, hi = lim
    ax.plot([lo, hi], [lo, hi], color=MUTED, linewidth=1.8, linestyle=(0, (6, 4)), zorder=1)
    ax.scatter(c["S"], c[m], s=90, color=DOT, edgecolors=SURF, linewidths=1.8, zorder=3)
    up, down = AREA[m]
    span = hi - lo
    ax.text(lo + 0.04 * span, hi - 0.04 * span, up + " ↑", ha="left", va="top", fontsize=15,
            color=MUTED, style="italic")
    ax.text(hi - 0.04 * span, lo + 0.04 * span, "↓ " + down, ha="right", va="bottom", fontsize=15,
            color=MUTED, style="italic")
    style(ax, ygrid=True, xgrid=True)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal", adjustable="box")
    ticks = np.round(np.arange(lo, hi + 1e-9, 0.1 if span > 0.3 else 0.05), 2)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xlabel(LABEL["S"])
    ax.set_ylabel(LABEL[m])
    place_labels(ax, c["S"].to_numpy(), c[m].to_numpy(), [str(s) for s in c.index], label_size)


def heading(fig, title: str, subtitle: str, size: float = 23) -> None:
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=size, fontweight="bold", color=INK)
    fig.text(0.012, 0.905, subtitle, ha="left", va="top", fontsize=16, color=INK2)


# ------------------------------------------------------------------ figures
def fig5b(c: pd.DataFrame, lim) -> dict:
    k = compare(c, "SW")
    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    ax = fig.add_axes([0.075, 0.15, 0.50, 0.68])      # square box set by set_aspect
    scatter(ax, c, "SW", lim, label_size=12)
    heading(fig, TITLE, counts_text(k, "SW higher than S in") + ". Median correlation: "
            f"S {k['median_S']:.2f}, SW {k['median_m']:.2f}", size=21)
    fig.text(0.56, 0.62, "How to read", fontsize=16, fontweight="bold", color=INK, va="top")
    fig.text(0.56, 0.57,
             "Each dot is one season, predicted by models\nfitted to the other 19 seasons.\n\n"
             "Above the dashed line: adding weather made\nthe predicted weekly shape match the\n"
             "observed one better. Below it: worse.\n\n"
             "Dots spread on both sides: weather\nhelped in some seasons and hurt in others.",
             fontsize=14, color=INK2, va="top", linespacing=1.35)
    footnote(fig, NOTE)
    save(fig, "fig5b_slide")
    return k


def fig5(c: pd.DataFrame, lim) -> list[dict]:
    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    ks = []
    for j, (m, letter) in enumerate((("SW", "A"), ("W", "B"))):
        k = compare(c, m)
        ks.append(k)
        ax = fig.add_axes([0.08 + 0.495 * j, 0.125, 0.41, 0.575], anchor="W")
        scatter(ax, c, m, lim, label_size=10.5)
        ax.set_title(f"{letter}. {LABEL[m]} vs {LABEL['S']}", loc="left", fontsize=16,
                     fontweight="bold", color=INK, pad=44)
        ax.text(0, 1.025, counts_text(k, "Above the line in") + "\n"
                f"Median: S {k['median_S']:.2f}, {m} {k['median_m']:.2f}",
                transform=ax.transAxes, ha="left", va="bottom", fontsize=13, color=INK2)
    heading(fig, TITLE, "Weekly statewide correlation, predicted vs observed, in each of the 20 "
            "held-out seasons", size=21)
    footnote(fig, NOTE)
    save(fig, "fig5_absolute_scores")
    return ks


# ------------------------------------------------------------------ manifest
def manifest() -> None:
    new = [MP / "src" / "v2_figure5.py", OUT / "fig5_season_scores.csv", OUT / "fig5_summary.csv"]
    new += [FIGDIR / f"{s}.{e}" for s in ("fig5b_slide", "fig5_absolute_scores") for e in ("png", "svg")]
    v1 = [FIGDIR / f"{s}_v1.{e}" for s in ("fig5_absolute_scores", "fig5b_slide") for e in ("png", "svg")]
    v1 = [p for p in v1 if p.exists()]
    edited = [MP / "DEVIATIONS.md", MP / "run_all", FIGDIR / "CAPTIONS.md"]

    def line(p):
        st = p.stat()
        ts = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds")
        return (f"{st.st_size:>10}  {ts:<25}  {hashlib.sha256(p.read_bytes()).hexdigest()}  "
                f"{p.relative_to(MP).as_posix()}")
    hdr = f"{'bytes':>10}  {'modified_utc':<25}  {'sha256':<64}  path"
    lines = [f"MANIFEST for figure5_v2 (DEVIATIONS.md D22) - written "
             f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}",
             "Descriptive Figure 5; not pre-specified. Paths relative to model_prediction/. "
             "Timestamps are last-modified, UTC.", "",
             "New files (current version: scatter vs S with the y = x line):", hdr] + [
             line(p) for p in new]
    if v1:
        lines += ["", "First version of Figure 5, renamed to *_v1 and kept unchanged (not regenerated):",
                  hdr] + [line(p) for p in v1]
    lines += ["", "Existing files edited for D22 (state at the time of writing):", hdr] + [
              line(p) for p in edited]
    (OUT / "MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    compute()
    c = load_corr()
    lim = axis_range(c)
    k_slide = fig5b(c, lim)
    ks = fig5(c, lim)
    manifest()
    print(f"axis range {lim[0]:.2f}-{lim[1]:.2f}")
    for k in ks:
        print(f"{k['model']} vs S: higher {k['higher']}, equal to 2 dp {k['ties']} {k['tie_seasons']}, "
              f"lower {k['lower']}; median S {k['median_S']:.4f}, {k['model']} {k['median_m']:.4f}")
    print("wrote outputs/figure5_v2/ and Figure 5 to outputs/figures_v2/")
