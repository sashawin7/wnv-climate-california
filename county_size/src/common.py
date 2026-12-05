"""Shared data loading, funnel limits, style and label placement for the county_size figures.

Everything reads the read-only county-week table and the county definitions written by
build_definitions.py (size group, region, mean population, person-years).
"""

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import poisson

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SRC = Path(__file__).resolve().parent
OUT = SRC.parent                       # county_size/
ROOT = OUT.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
DEFS = OUT / "county_definitions.csv"
FIG_DIR = OUT / "figures"
TAB_DIR = OUT / "tables"

YEARS = (2006, 2025)
CUTOFF = 250_000
LARGE, SMALL = "Large", "Small"
GROUPS = [LARGE, SMALL]
REGION_ORDER = ["Central Valley", "Southern California", "Other California"]

# ---------------------------------------------------------------------------
# Style (matches visualizations/: Arial, same ink, muted text and grid colors)
# ---------------------------------------------------------------------------
GROUP_COLOR = {LARGE: "#2a78d6", SMALL: "#eb6834"}   # blue, orange
GROUP_LABEL = {LARGE: "Large counties, 250,000+ residents",
               SMALL: "Small counties, under 250,000"}
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"
REF = "#8f8d88"          # reference lines (state average, cutoff)
LIMIT_COLOR = "#8f8d88"  # funnel limits (lighter than the state-average line)
STATE_LINE = "#0b0b0b"  # state average
SOURCE = "Source: CDPH WNV human cases; Census population"

# Muted region colors for the heatmap strip: no blue, orange or purple (the heatmap
# ramp), and clearly different in lightness so they also separate in grayscale.
REGION_COLOR = {
    "Central Valley": "#93ad8a",       # sage green, medium
    "Southern California": "#d8c9a3", # sand, light
    "Other California": "#6f767d",    # slate gray, dark
}

FS = dict(title=22, subtitle=14.5, axis=14, tick=12.5, legend=13, note=11.5,
          label=10.5, source=10.5)

plt.rcParams.update({
    "font.family": "Arial",
    "svg.fonttype": "none",  # keep text as text in the SVG
    "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT_MUTED,
    "xtick.color": TEXT_MUTED,
    "ytick.color": TEXT_MUTED,
})


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_definitions() -> pd.DataFrame:
    t = pd.read_csv(DEFS)
    if len(t) != 58 or t["county"].nunique() != 58:
        raise SystemExit("county_definitions.csv must have 58 counties; re-run build_definitions.py")
    return t


def load_county_years() -> pd.DataFrame:
    """One row per county x MMWR year (2006-2025): annual cases (all weeks), population,
    annual incidence per 100,000, plus size group and region from the definitions."""
    df = pd.read_csv(DATA, usecols=["county", "mmwr_year", "wnv_cases", "population"])
    df = df[df["mmwr_year"].between(*YEARS)]
    cy = (df.groupby(["county", "mmwr_year"], as_index=False)
            .agg(cases=("wnv_cases", "sum"), population=("population", "first")))
    cy["incidence"] = cy["cases"] / cy["population"] * 1e5
    defs = load_definitions()[["county", "size_group", "region"]]
    cy = cy.merge(defs, on="county", how="left", validate="many_to_one")
    if cy["size_group"].isna().any() or len(cy) != 58 * 20:
        raise SystemExit("County-years do not match county_definitions.csv")
    return cy


def state_rate(t: pd.DataFrame) -> float:
    """Statewide pooled rate, cases per person-year."""
    return t["total_cases"].sum() / t["person_years"].sum()


# ---------------------------------------------------------------------------
# Funnel limits: exact Poisson, smoothed between whole-number counts
# ---------------------------------------------------------------------------
def poisson_limit(p: float, expected) -> np.ndarray:
    """Count at probability level p for a Poisson with mean `expected`.

    Exact Poisson quantiles jump in whole numbers, which draws a staircase. Following
    Spiegelhalter (2005, Statistics in Medicine 24:1185), interpolate between the two
    whole numbers around the quantile so the limit is a smooth curve that still comes
    from the exact Poisson distribution (no normal approximation)."""
    e = np.asarray(expected, dtype=float)
    r = poisson.ppf(p, e)
    f_r = poisson.cdf(r, e)
    f_rm1 = poisson.cdf(r - 1, e)
    with np.errstate(invalid="ignore", divide="ignore"):
        alpha = np.where(f_r > f_rm1, (f_r - p) / (f_r - f_rm1), 0.0)
    return np.clip(r - alpha, 0, None)


LIMITS = {"95%": (0.025, 0.975), "99.8%": (0.001, 0.999)}


def funnel_table(t: pd.DataFrame) -> pd.DataFrame:
    """Per county: expected cases at the state rate, limits, and where it falls."""
    t = t.copy()
    rate = state_rate(t)
    t["expected"] = rate * t["person_years"]
    t["incidence"] = t["total_cases"] / t["person_years"] * 1e5
    for name, (lo, hi) in LIMITS.items():
        t[f"lo_{name}"] = poisson_limit(lo, t["expected"])
        t[f"hi_{name}"] = poisson_limit(hi, t["expected"])
    # "Above" / "below" use the same limit that is drawn, so the picture and the
    # list always agree. Exact one-sided tail probabilities are kept as a check.
    t["position"] = np.select(
        [t["total_cases"] > t["hi_99.8%"], t["total_cases"] < t["lo_99.8%"],
         t["total_cases"] > t["hi_95%"], t["total_cases"] < t["lo_95%"]],
        ["above 99.8%", "below 99.8%", "above 95% only", "below 95% only"],
        default="inside 95%")
    t["p_as_high"] = poisson.sf(t["total_cases"] - 1, t["expected"])
    t["p_as_low"] = poisson.cdf(t["total_cases"], t["expected"])
    return t


def funnel_curves(rate: float, xmin: float, xmax: float, n: int = 600) -> pd.DataFrame:
    """Limit curves in incidence units over a grid of average populations.
    Person-years = 20 x average population exactly (20 annual values)."""
    x = np.geomspace(xmin, xmax, n)
    py = x * (YEARS[1] - YEARS[0] + 1)
    e = rate * py
    out = pd.DataFrame({"pop": x})
    for name, (lo, hi) in LIMITS.items():
        out[f"lo_{name}"] = poisson_limit(lo, e) / py * 1e5
        out[f"hi_{name}"] = poisson_limit(hi, e) / py * 1e5
    return out


# ---------------------------------------------------------------------------
# Axes and titles
# ---------------------------------------------------------------------------
def style_axes(ax, ygrid=True):
    """White, light horizontal gridlines only, no box."""
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.grid(False)
    if ygrid:
        ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=FS["tick"], colors=TEXT_MUTED, length=0)


def wrap(text: str, size: float, inches: float, bold: bool = False) -> str:
    """Wrap to fit `inches` at `size` pt (average Arial glyph ~0.47 em; bold ~0.51)."""
    return textwrap.fill(text, max(20, int(inches / (size * (0.51 if bold else 0.47) / 72))))


def header(fig, title: str, subtitle: str, left_in: float = 0.45, top_in: float = 0.3,
           right_in: float = 0.45) -> float:
    """Bold title and smaller gray subtitle, left-aligned. Returns the inches used from
    the top, so the caller can place the panels below without overlap."""
    W, H = fig.get_size_inches()
    avail = W - left_in - right_in
    y = H - top_in
    title = wrap(title, FS["title"], avail, bold=True)
    fig.text(left_in / W, y / H, title, ha="left", va="top", fontsize=FS["title"],
             fontweight="bold", color=TEXT, linespacing=1.15)
    y -= (title.count("\n") + 1) * FS["title"] * 1.25 / 72 + 0.08
    sub = wrap(subtitle, FS["subtitle"], avail)
    fig.text(left_in / W, y / H, sub, ha="left", va="top", fontsize=FS["subtitle"],
             color=TEXT_MUTED, linespacing=1.3)
    y -= (sub.count("\n") + 1) * FS["subtitle"] * 1.3 / 72
    return H - y


def source_line(fig, text: str = SOURCE, right_in: float = 0.45, bottom_in: float = 0.2):
    W, H = fig.get_size_inches()
    fig.text(1 - right_in / W, bottom_in / H, text, ha="right", va="bottom",
             fontsize=FS["source"], color=TEXT_MUTED)


def save(fig, stem: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"{stem}.{ext}", dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved county_size/figures/{stem}.png and .svg")


def save_table(df: pd.DataFrame, name: str) -> None:
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB_DIR / name, index=False, float_format="%.4f")
    print(f"Saved county_size/tables/{name}")


# ---------------------------------------------------------------------------
# Label placement: try fixed offsets around each point (nearest first) and keep the
# first that stays inside the plot and does not cover another label or point. A label
# moved away from its point gets a thin leader line, and that line may not cross
# another leader line, run through a label, or pass over another point. If no offset
# meets all of that, a second pass drops the leader-line rules. No extra packages.
# ---------------------------------------------------------------------------
def _offsets():
    """Candidate offsets in points, nearest first, in 16 directions."""
    out = []
    for r in (9, 15, 24, 34, 46, 60, 76, 94, 115):
        for k in range(16):
            a = np.pi * k / 8
            out.append((r * np.cos(a), r * np.sin(a)))
    return out


LEADER_MIN = 12  # points; labels moved farther than this get a leader line


def _ccw(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def _seg_cross(p1, p2, q1, q2) -> bool:
    d1, d2 = _ccw(q1, q2, p1), _ccw(q1, q2, p2)
    d3, d4 = _ccw(p1, p2, q1), _ccw(p1, p2, q2)
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def _seg_hits_box(p1, p2, b, pad=0.0) -> bool:
    x0, y0, x1, y1 = b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad
    for q in (p1, p2):
        if x0 < q[0] < x1 and y0 < q[1] < y1:
            return True
    edges = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
             ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    return any(_seg_cross(p1, p2, e1, e2) for e1, e2 in edges)


def _seg_point_dist(p1, p2, pts):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    d = p2 - p1
    L = (d ** 2).sum()
    tt = np.clip(((pts - p1) @ d) / L, 0, 1) if L > 0 else np.zeros(len(pts))
    proj = p1 + tt[:, None] * d
    return np.hypot(*(pts - proj).T)


def _box_dist(b, pts):
    """Distance in pixels from a box to each point (0 if inside)."""
    dx = np.maximum(np.maximum(b[0] - pts[:, 0], 0), pts[:, 0] - b[2])
    dy = np.maximum(np.maximum(b[1] - pts[:, 1], 0), pts[:, 1] - b[3])
    return np.hypot(dx, dy)


def place_labels(ax, items, fontsize=FS["label"], avoid_xy=None, point_radius=5.5,
                 color=TEXT):
    """items: list of (x, y, text) in data coords, highest priority first.
    avoid_xy: (N, 2) data coords of all plotted points (labels must not cover them).
    Returns the texts that could not be placed (so the caller can report them)."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_px = ax.transData.transform
    k = fig.dpi / 72
    ax_box = ax.get_window_extent(renderer)
    points = to_px(np.asarray(avoid_xy)) if avoid_xy is not None else np.empty((0, 2))
    pr = point_radius * k
    boxes, segs, failed, relaxed = [], [], [], []

    def ok(box, own, anchor, leader, strict):
        if (box[0] < ax_box.x0 or box[2] > ax_box.x1 or
                box[1] < ax_box.y0 or box[3] > ax_box.y1):
            return False
        pad = 2 * k
        for t in boxes:
            if not (box[2] + pad < t[0] or box[0] - pad > t[2] or
                    box[3] + pad < t[1] or box[1] - pad > t[3]):
                return False
        d = _box_dist(box, points)
        if (d < pr).any():
            return False
        others = np.hypot(points[:, 0] - own[0], points[:, 1] - own[1]) > 0.5
        if not leader:
            # Without a leader line the label must sit clearly nearer its own point
            # than any other point, so it is never read as naming a neighbor.
            d_own = _box_dist(box, np.array([own]))[0]
            return not (others.any() and d[others].min() < d_own + 4 * k)
        if not strict:
            return True
        if any(_seg_hits_box(own, anchor, t, pad) for t in boxes):
            return False
        if any(_seg_hits_box(s1, s2, box, pad) for s1, s2 in segs):
            return False
        if any(_seg_cross(own, anchor, s1, s2) for s1, s2 in segs):
            return False
        if others.any() and (_seg_point_dist(own, anchor, points[others]) < pr).any():
            return False
        return True

    for x, y, text in items:
        px, py = to_px((x, y))
        probe = ax.text(0, 0, text, fontsize=fontsize)
        bb = probe.get_window_extent(renderer)
        probe.remove()
        w, h = bb.width + 2, bb.height + 1
        placed = False
        for strict in (True, False):
            for dx, dy in _offsets():
                cx, cy = px + dx * k, py + dy * k
                # anchor the label on the side facing away from the point
                x0 = cx if dx > 1 else (cx - w if dx < -1 else cx - w / 2)
                y0 = cy if dy > 1 else (cy - h if dy < -1 else cy - h / 2)
                box = (x0, y0, x0 + w, y0 + h)
                leader = np.hypot(dx, dy) > LEADER_MIN
                if ok(box, (px, py), (cx, cy), leader, strict):
                    boxes.append(box)
                    if leader:
                        segs.append(((px, py), (cx, cy)))
                    ha = "left" if dx > 1 else ("right" if dx < -1 else "center")
                    va = "bottom" if dy > 1 else ("top" if dy < -1 else "center")
                    ax.annotate(text, xy=(x, y), xytext=(dx, dy), textcoords="offset points",
                                ha=ha, va=va, fontsize=fontsize, color=color, zorder=6,
                                arrowprops=dict(arrowstyle="-", color="#a9a7a1", lw=0.6,
                                                shrinkA=0, shrinkB=4) if leader else None)
                    placed = True
                    if not strict:
                        relaxed.append(text)
                    break
            if placed:
                break
        if not placed:
            failed.append(text)
    if relaxed:
        print(f"NOTE: leader lines may cross for {relaxed}")
    return failed
