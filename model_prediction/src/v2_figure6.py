"""Corrected run (v2): descriptive Figure 6, per-season log scores, S vs SW and S vs W (D23).

NOT pre-specified; descriptive only. Requested by the plan author after the results were seen,
as a complement to Figure 3 in the same metric. Reads existing per-season held-out log scores
only; nothing is refitted, and no score, decision rule (R1-R4) or check (C1-C7) is changed.
Figure 5 (D22) and its files are not touched.

Inputs (read only):
  - outputs/stage2_v2/season_scores.csv: mean log score per county-week per model x season,
    the source of the corrected R1 and R3 (S is the original S, not refitted, D21)
  - outputs/stage2_v2/decision_rules.csv: the corrected R1 and R3 results, used only to
    verify that the per-season values reproduce them (the script stops if they do not)

Outputs:
  - outputs/figure6_v2/fig6_data.csv     model, season, observed_season_total, mean_logscore
  - outputs/figure6_v2/fig6_summary.csv  per model: range and mean of the per-season scores;
        for SW and W: mean difference from S, seasons above S, largest |difference| from S
  - outputs/figures_v2/fig6_slide.{png,svg}            slide: SW vs S, one dot per season
  - outputs/figures_v2/fig6_absolute_scores.{png,svg}  paper/backup: (A) SW vs S, (B) W vs S
  - outputs/figure6_v2/MANIFEST.txt                    SHA-256 of every file above

"Higher than S" counts seasons with (model - S) > 0 at full precision, the same count as
"seasons won" in R1 and R3 (src/stage2_summarize.py, compare()).

Usage: python src/v2_figure6.py
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import stage3_style
from stage3_style import GRID, INK, INK2, MP, MUTED, SLIDE, SURF, footnote, plt, save, style

O = MP / "outputs"
OUT2 = O / "stage2_v2"
OUT = O / "figure6_v2"
FIGDIR = O / "figures_v2"
stage3_style.FIGDIR = FIGDIR          # save() writes here
SEASONS = list(range(2006, 2026))
MODELS = ["S", "SW", "W"]
RULE = {"SW": ("R1", -0.0021, 8), "W": ("R3", -0.0031, 8)}   # reported values (REPORT.md)

TITLE = "Weather changes the score far less than the seasons differ from each other"
NOTE = ("Log score = log of the probability the model gave to the observed count, averaged over "
        "county-weeks in each held-out season.\nNot pre-specified; descriptive only (D23).")
NAME = {"S": "season only (S)", "SW": "season + weather (SW)", "W": "weather only (W)"}
AREA = {"SW": ("weather helped", "weather hurt"), "W": ("W higher than S", "W lower than S")}
DOT = INK2                            # one neutral dot colour, as in Figure 5


def minus(v: float, nd: int = 4) -> str:
    return f"{v:.{nd}f}".replace("-", "−")


# ------------------------------------------------------------------ data and verification
def build() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    sc = pd.read_csv(OUT2 / "season_scores.csv")
    d = sc[sc["model"].isin(MODELS)].rename(columns={"observed": "observed_season_total",
                                                     "logscore": "mean_logscore"})
    d = d[["model", "season", "observed_season_total", "mean_logscore"]].sort_values(
        ["model", "season"], key=lambda s: s.map({m: i for i, m in enumerate(MODELS)})
        if s.name == "model" else s).reset_index(drop=True)
    assert d.groupby("model")["season"].apply(lambda s: sorted(s) == SEASONS).all()
    assert d.groupby("season")["observed_season_total"].nunique().eq(1).all()
    wide = d.pivot(index="season", columns="model", values="mean_logscore")

    # Verify: these are the values behind R1 (SW vs S) and R3 (W vs S)
    rules = pd.read_csv(OUT2 / "decision_rules.csv").set_index("rule")
    checks = {}
    for m, (rule, rep_gain, rep_won) in RULE.items():
        diff = wide[m] - wide["S"]
        r = rules.loc[rule]
        assert r["model"] == m and r["reference"] == "S"
        ok = (np.isclose(diff.mean(), r["mean_gain"], rtol=0, atol=1e-12)
              and int((diff > 0).sum()) == int(r["seasons_won"])
              and round(diff.mean(), 4) == rep_gain and int((diff > 0).sum()) == rep_won)
        checks[m] = {"rule": rule, "mean_diff": diff.mean(), "rule_mean_gain": r["mean_gain"],
                     "higher": int((diff > 0).sum()), "rule_won": int(r["seasons_won"]), "ok": ok}
        if not ok:
            raise SystemExit(f"STOP: per-season log scores do not reproduce {rule}: {checks[m]}")

    rows = []
    for m in MODELS:
        v = wide[m]
        row = {"model": m, "mean_logscore": v.mean(), "min_logscore": v.min(),
               "season_min": int(v.idxmin()), "max_logscore": v.max(),
               "season_max": int(v.idxmax()), "range_logscore": v.max() - v.min()}
        if m != "S":
            diff = v - wide["S"]
            row.update({"mean_diff_vs_S": diff.mean(), "seasons_higher_than_S": int((diff > 0).sum()),
                        "n_seasons": len(diff), "max_abs_diff_vs_S": diff.abs().max(),
                        "season_max_abs_diff": int(diff.abs().idxmax()),
                        "diff_at_max": diff[diff.abs().idxmax()],
                        "verified_rule": RULE[m][0]})
        rows.append(row)
    summ = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "fig6_data.csv", index=False)
    summ.to_csv(OUT / "fig6_summary.csv", index=False)
    return wide, summ, checks


def axis_range(wide: pd.DataFrame) -> tuple[float, float]:
    """One range for every axis, from the data, in steps of 0.05."""
    v = wide[MODELS].to_numpy()
    return np.floor((v.min() - 0.01) * 20) / 20, np.ceil((v.max() + 0.01) * 20) / 20


# ------------------------------------------------------------------ year labels
def place_labels(ax, x, y, labels, fontsize: float, avoid=(), avoid_boxes=()) -> None:
    """Year labels without overlaps (adjustText is not installed). Same method as Figure 5
    (src/v2_figure5.py), plus `avoid`: text artists (the diagonal label, the corner labels)
    that year labels must not cover. Candidate spots around each dot are chosen jointly, with
    a strong penalty if a label would sit nearer another dot than its own; a thin leader line
    is drawn when a label had to move away from its dot."""
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    pts = ax.transData.transform(np.column_stack([x, y]))
    n = len(pts)
    r_dot = 0.07 * fig.dpi
    pad = 0.06 * fig.dpi
    axbb = ax.get_window_extent(rend)
    obstacles = []
    for a in avoid:
        b = a.get_window_extent(rend)
        obstacles.append((b.x0 - 3, b.y0 - 3, b.x1 + 3, b.y1 + 3))
    obstacles += list(avoid_boxes)
    texts, cands = [], []
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
    for i in range(n):
        t = ax.text(0, 0, labels[i], fontsize=fontsize, color=INK2, ha="center", va="center",
                    zorder=4)
        bb = t.get_window_extent(rend)
        w, h = bb.width + 4, bb.height + 2
        px, py = pts[i]
        cs = []
        for rad in (1.0, 1.5, 2.1, 2.9, 3.8):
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
        k += 50 * sum(overlap(box, o) for o in obstacles)
        for j, (qx, qy) in enumerate(pts):
            e = pad if j != i else 0
            k += (5 if j != i else 1) * overlap(box, (qx - r_dot - e, qy - r_dot - e,
                                                      qx + r_dot + e, qy + r_dot + e))
        dist = np.hypot(*(pts - (cx, cy)).T)
        others = np.arange(n) != i
        # a label clearly nearer another dot than its own would be read as that dot's label
        # (tolerance: dots that almost coincide, where the leader line shows the owner)
        if (dist[others] < dist[i] - 0.5 * r_dot).any():
            k += 1e7
        if rad > 1.0:                                        # leader line must not pass under
            seg = np.array([cx, cy]) - pts[i]                # another dot
            tt = np.clip(((pts - pts[i]) @ seg) / max(seg @ seg, 1e-9), 0, 1)
            near = np.hypot(*(pts - (pts[i] + tt[:, None] * seg)).T)
            if (near[others] < 1.2 * r_dot).any():
                k += 1e6
        return k + 3 * dist[i]

    choice = [0] * n
    boxes = [None] * n
    for _ in range(12):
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
        texts[i].set_position(ax.transData.inverted().transform((cx, cy)))
        if rad > 1.0:
            ex = np.clip(pts[i][0], box[0], box[2])
            ey = np.clip(pts[i][1], box[1], box[3])
            (lx, ly), (dx_, dy_) = ax.transData.inverted().transform([(ex, ey), pts[i]])
            ax.plot([dx_, lx], [dy_, ly], color=INK2, linewidth=0.8, zorder=2)


# ------------------------------------------------------------------ one scatter panel
def scatter(ax, wide: pd.DataFrame, m: str, lim, label_size: float, axis_size: float,
            two_line_labels: bool) -> None:
    lo, hi = lim
    span = hi - lo
    ax.plot([lo, hi], [lo, hi], color=MUTED, linewidth=1.8, linestyle=(0, (6, 4)), zorder=1)
    ax.scatter(wide["S"], wide[m], s=90, color=DOT, edgecolors=SURF, linewidths=1.8, zorder=3)
    style(ax, ygrid=True, xgrid=True)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal", adjustable="box")
    major = np.round(np.arange(np.ceil(lo * 10) / 10, hi + 1e-9, 0.1), 2)     # labelled
    minor = np.round(np.arange(lo, hi + 1e-9, 0.05), 2)                       # grid only
    for a in (ax.xaxis, ax.yaxis):
        a.set_ticks(major)
        a.set_ticks(minor, minor=True)
    ax.grid(which="minor", color=GRID, linewidth=1)
    ax.tick_params(which="minor", length=0)
    fmt = plt.FuncFormatter(lambda v, _: minus(v, 2))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    sep = "\n" if two_line_labels else " "
    ax.set_xlabel(f"Log score per county-week:{sep}{NAME['S']}", fontsize=axis_size)
    ax.set_ylabel(f"Log score per county-week:{sep}{NAME[m]}", fontsize=axis_size)
    up, down = AREA[m]
    corner = [ax.text(lo + 0.04 * span, hi - 0.04 * span, up + " ↑", ha="left", va="top",
                      fontsize=15, color=MUTED, style="italic"),
              ax.text(hi - 0.04 * span, lo + 0.04 * span, "↓ " + down, ha="right", va="bottom",
                      fontsize=15, color=MUTED, style="italic")]
    # Diagonal label, parallel to the line (45 degrees on equal axes). Every dot lies close to
    # the line, so the label is moved off it, into the empty lower-right half; year labels
    # avoid its rotated outline (a row of small boxes along the text, not its bounding box).
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    p = lo + 0.40 * span
    px, py = ax.transData.transform((p, p))
    off = 0.55 * fig.dpi
    cx, cy = px + off / np.sqrt(2), py - off / np.sqrt(2)
    text = f"Equal performance ({m} = S)"
    diag = ax.text(*ax.transData.inverted().transform((cx, cy)), text, rotation=45,
                   rotation_mode="anchor", ha="center", va="center", fontsize=13, color=MUTED,
                   zorder=2)
    probe = ax.text(0, 0, text, fontsize=13)
    tb = probe.get_window_extent(rend)
    probe.remove()
    hh = tb.height / 2 + 3
    diag_boxes = [(cx + s / np.sqrt(2) - hh, cy + s / np.sqrt(2) - hh,
                   cx + s / np.sqrt(2) + hh, cy + s / np.sqrt(2) + hh)
                  for s in np.linspace(-tb.width / 2, tb.width / 2, 14)]
    place_labels(ax, wide["S"].to_numpy(), wide[m].to_numpy(), [str(s) for s in wide.index],
                 label_size, avoid=corner, avoid_boxes=diag_boxes)


def heading(fig, title: str, subtitle: str, size: float = 21) -> None:
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=size, fontweight="bold", color=INK)
    fig.text(0.012, 0.905, subtitle, ha="left", va="top", fontsize=16, color=INK2)


# ------------------------------------------------------------------ figures
def fig6_slide(wide: pd.DataFrame, lim) -> None:
    diff = wide["SW"] - wide["S"]
    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    ax = fig.add_axes([0.085, 0.17, 0.50, 0.66])
    scatter(ax, wide, "SW", lim, label_size=12, axis_size=15, two_line_labels=False)
    heading(fig, TITLE, f"SW higher than S in {int((diff > 0).sum())} of {len(diff)} seasons; "
            f"average difference {minus(diff.mean())} per county-week (Figure 3)")
    x0 = 0.585
    fig.text(x0, 0.76, "How to read", fontsize=16, fontweight="bold", color=INK, va="top")
    fig.text(x0, 0.71,
             "Each dot is one held-out season, predicted by\nmodels fitted to the other 19.\n\n"
             "Log scores are negative: closer to 0 = better.\n\n"
             "Above the dashed line: SW gave more probability\nto what actually happened "
             "than S.\n\n"
             "Spread along the line: how much the seasons\ndiffer from each other.\n\n"
             "Distance from the line: the effect of adding\nweather.",
             fontsize=14, color=INK2, va="top", linespacing=1.35)
    footnote(fig, NOTE)
    save(fig, "fig6_slide")


def fig6_paper(wide: pd.DataFrame, lim) -> None:
    fig = plt.figure(figsize=SLIDE, facecolor=SURF)
    for j, (m, letter) in enumerate((("SW", "A"), ("W", "B"))):
        diff = wide[m] - wide["S"]
        ax = fig.add_axes([0.105 + 0.49 * j, 0.195, 0.38, 0.505], anchor="W")
        scatter(ax, wide, m, lim, label_size=10, axis_size=14, two_line_labels=True)
        ax.set_title(f"{letter}. {NAME[m][0].upper() + NAME[m][1:]} vs {NAME['S']}", loc="left",
                     fontsize=16, fontweight="bold", color=INK, pad=44)
        ax.text(0, 1.025, f"Above the line in {int((diff > 0).sum())} of {len(diff)} seasons\n"
                f"Mean difference {minus(diff.mean())} per county-week",
                transform=ax.transAxes, ha="left", va="bottom", fontsize=13, color=INK2)
    heading(fig, TITLE, "Mean log score per county-week in each of the 20 held-out seasons "
            "(closer to 0 = better)")
    footnote(fig, NOTE)
    save(fig, "fig6_absolute_scores")


# ------------------------------------------------------------------ manifest
def manifest() -> None:
    new = [MP / "src" / "v2_figure6.py", OUT / "fig6_data.csv", OUT / "fig6_summary.csv"]
    new += [FIGDIR / f"{s}.{e}" for s in ("fig6_slide", "fig6_absolute_scores") for e in ("png", "svg")]
    edited = [MP / "DEVIATIONS.md", MP / "run_all", FIGDIR / "CAPTIONS.md"]

    def line(p):
        st = p.stat()
        ts = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds")
        return (f"{st.st_size:>10}  {ts:<25}  {hashlib.sha256(p.read_bytes()).hexdigest()}  "
                f"{p.relative_to(MP).as_posix()}")
    hdr = f"{'bytes':>10}  {'modified_utc':<25}  {'sha256':<64}  path"
    lines = [f"MANIFEST for figure6_v2 (DEVIATIONS.md D23) - written "
             f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}",
             "Descriptive Figure 6; not pre-specified. Paths relative to model_prediction/. "
             "Timestamps are last-modified, UTC.", "",
             "New files:", hdr] + [line(p) for p in new] + [
             "", "Existing files edited for D23 (state at the time of writing):", hdr] + [
             line(p) for p in edited]
    (OUT / "MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    wide, summ, checks = build()
    for m, c in checks.items():
        print(f"VERIFIED {c['rule']}: mean({m} - S) = {c['mean_diff']:+.6f} "
              f"(decision_rules.csv {c['rule_mean_gain']:+.6f}); {m} > S in {c['higher']} of 20 "
              f"(seasons_won {c['rule_won']})")
    lim = axis_range(wide)
    fig6_slide(wide, lim)
    fig6_paper(wide, lim)
    manifest()
    print(f"axis range {lim[0]:.2f} to {lim[1]:.2f}")
    with pd.option_context("display.width", 200, "display.precision", 5):
        print(summ.to_string(index=False))
    print("wrote outputs/figure6_v2/ and Figure 6 to outputs/figures_v2/")
