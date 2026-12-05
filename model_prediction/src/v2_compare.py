"""Corrected run (v2): side-by-side table, original (shared lag matrix) vs corrected (separate
lag-matrix copies), for R1-R3, the S2 result, every sensitivity analysis and the 2026 test
(DEVIATIONS.md D21). Reads saved result tables only; computes no new score.

Writes outputs/stage3_v2/comparison_original_vs_corrected.csv and
outputs/stage3_v2/comparison_original_vs_corrected.md.
Usage: python src/v2_compare.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MP = Path(__file__).resolve().parent.parent
O = MP / "outputs"
RUNS = {"original": (O / "stage2", O / "stage3"), "corrected": (O / "stage2_v2", O / "stage3_v2")}


def rec(r) -> dict:
    if r is None:
        return {"mean_gain": np.nan, "lo": np.nan, "hi": np.nan, "won": "", "passes": "missing"}
    if "status" in r and isinstance(r.get("status"), str) and r["status"] == "INCOMPLETE":
        return {"mean_gain": np.nan, "lo": np.nan, "hi": np.nan, "won": "", "passes": "INCOMPLETE"}
    p = r.get("passes", np.nan)
    if "passes_R1_style" in r:
        p = r["passes_R1_style"]
    ptxt = "n/a (no pass/fail)" if (p is np.nan or (isinstance(p, float) and np.isnan(p))) else \
        ("passes" if str(p) == "True" else "does not pass")
    return {"mean_gain": r["mean_gain"], "lo": r["boot_lo"], "hi": r["boot_hi"],
            "won": f"{int(r['seasons_won'])}/{int(r['n_seasons'])}", "passes": ptxt,
            "level": r["interval_level"]}


def load(run: str) -> dict:
    s2, s3 = RUNS[run]
    out = {}
    dr = pd.read_csv(s2 / "decision_rules.csv")
    for _, r in dr.iterrows():
        out[("Main (Stage 2)", r["rule"])] = r.to_dict()
    f = s2 / "s2_result.csv"
    out[("S2 county-specific timing", "R1 style: S2-SW vs S2-S")] = \
        pd.read_csv(f).iloc[0].to_dict() if f.exists() else None
    f = s3 / "sensitivity_rules.csv"
    if f.exists():
        for _, r in pd.read_csv(f).iterrows():
            out[(r["analysis"], r["rule"])] = r.to_dict()
    return out


def main() -> None:
    A, B = load("original"), load("corrected")
    keys = list(dict.fromkeys(list(A) + list(B)))
    rows = []
    for k in keys:
        a, b = rec(A.get(k)), rec(B.get(k))
        lvl = b.get("level", a.get("level", np.nan))
        rows.append({"analysis": k[0], "rule": k[1], "interval_level": lvl,
                     **{f"original_{c}": v for c, v in a.items() if c != "level"},
                     **{f"corrected_{c}": v for c, v in b.items() if c != "level"}})
    # 2026 test
    t = {run: pd.read_csv(RUNS[run][1] / "final2026_scores.csv").set_index("model") for run in RUNS}
    for m in t["corrected"].index:
        if m == "S":
            continue
        a, b = t["original"].loc[m], t["corrected"].loc[m]
        rows.append({"analysis": "2026 test (weeks 22-35)", "rule": f"{m}: gain vs S (one season, no interval)",
                     "interval_level": np.nan,
                     "original_mean_gain": a["gain_vs_S_2026"], "original_lo": np.nan, "original_hi": np.nan,
                     "original_won": f"above {int(a['heldout_full_season_n_below_2026'])}/20 held-out",
                     "original_passes": f"predicted {a['predicted_2026']:.0f} of {int(a['observed_2026'])}",
                     "corrected_mean_gain": b["gain_vs_S_2026"], "corrected_lo": np.nan, "corrected_hi": np.nan,
                     "corrected_won": f"above {int(b['heldout_full_season_n_below_2026'])}/20 held-out",
                     "corrected_passes": f"predicted {b['predicted_2026']:.0f} of {int(b['observed_2026'])}"})
    df = pd.DataFrame(rows)
    df.to_csv(O / "stage3_v2" / "comparison_original_vs_corrected.csv", index=False)

    def iv(m, lo, hi):
        if pd.isna(m):
            return "—"
        return f"{m:+.4f}" + ("" if pd.isna(lo) else f" [{lo:+.4f}, {hi:+.4f}]")
    md = ["| Analysis | Comparison | Interval | Original (shared lag matrix) | Won | Result | "
          "Corrected (separate copies) | Won | Result |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        lv = "" if pd.isna(r.interval_level) else f"{100 * r.interval_level:.1f}%"
        md.append(f"| {r.analysis} | {r.rule} | {lv} | {iv(r.original_mean_gain, r.original_lo, r.original_hi)} | "
                  f"{r.original_won} | {r.original_passes} | "
                  f"{iv(r.corrected_mean_gain, r.corrected_lo, r.corrected_hi)} | {r.corrected_won} | "
                  f"{r.corrected_passes} |")
    (O / "stage3_v2" / "comparison_original_vs_corrected.md").write_text("\n".join(md) + "\n",
                                                                        encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
