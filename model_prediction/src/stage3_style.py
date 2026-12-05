"""Shared look for the Stage 3 slide figures (16:9, large text, colorblind-safe).

Colours: the dataviz reference palette (light mode). Slot 1 blue and slot 2 orange are a
validated adjacent pair, and the first three slots also pass the all-pairs colour-vision
checks. Text always uses the ink colours, never a series colour.
"""
from __future__ import annotations

import os
from pathlib import Path

MP = Path(__file__).resolve().parent.parent
os.environ.setdefault("MPLCONFIGDIR", str(MP / ".cache" / "mpl"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
FIGDIR = MP / "outputs" / "figures"
SLIDE = (13.333, 7.5)          # inches, 16:9

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 16,
    "axes.titlesize": 17,
    "axes.labelsize": 16,
    "xtick.labelsize": 14,
    "ytick.labelsize": 14,
    "legend.fontsize": 15,
    "svg.fonttype": "none",     # keep text as text in the SVG
    "axes.edgecolor": INK2,
    "text.color": INK,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
})


def style(ax, ygrid: bool = True, xgrid: bool = False) -> None:
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    if ygrid:
        ax.grid(axis="y", color=GRID, linewidth=1)
    if xgrid:
        ax.grid(axis="x", color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def title_block(fig, title: str, subtitle: str = "") -> None:
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=24, fontweight="bold",
             color=INK)
    if subtitle:
        fig.text(0.012, 0.915, subtitle, ha="left", va="top", fontsize=16, color=INK2)


def footnote(fig, text: str) -> None:
    fig.text(0.012, 0.012, text, ha="left", va="bottom", fontsize=12, color=MUTED)


def save(fig, stem: str) -> list[Path]:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    out = []
    for ext, kw in (("png", {"dpi": 300}), ("svg", {})):
        p = FIGDIR / f"{stem}.{ext}"
        tmp = p.with_name(p.name + ".partial")
        fig.savefig(tmp, format=ext, facecolor=SURF, **kw)
        os.replace(tmp, p)
        out.append(p)
    plt.close(fig)
    return out
