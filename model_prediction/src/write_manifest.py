"""Write outputs/<stage>/MANIFEST.txt: every file written in that stage, with size,
last-modified timestamp and SHA-256 (ANALYSIS_PLAN.md Section 9).

Usage: python src/write_manifest.py stage1

Which files belong to which stage is listed explicitly below, so the manifest is a complete
record of what the stage produced rather than a directory snapshot.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

MP = Path(__file__).resolve().parent.parent

STAGE_FILES = {
    "stage1": [
        # plan freeze (Task 0) and deviations log
        "ANALYSIS_PLAN_frozen_2026-11-13.md",
        "ANALYSIS_PLAN_frozen_2026-11-13.sha256",
        "DEVIATIONS.md",
        # proposal and entry point
        "STAGE1_PROPOSAL.md",
        "run_all",
        # code
        "src/stage1_data_review.py",
        "src/stage1_timed_fit.R",          # D1 (did not finish; kept as record)
        "src/stage1_timed_fit_bam.R",      # D2
        "src/write_manifest.py",
        # environment record
        "outputs/environment/python_packages.txt",
        "outputs/environment/python_version.txt",
        "outputs/environment/R_sessionInfo.txt",
        # stage 1 outputs (all files in outputs/stage1 except the manifest itself)
        "outputs/stage1/*",
    ],
    "stage2": [
        # deviations log (D7-D11 added in Stage 2) and entry point (Stage 2 steps added)
        "DEVIATIONS.md",
        "run_all",
        # code
        "src/stage2_common.R",
        "src/stage2_fit_folds.R",
        "src/stage2_full_fit_checks.R",
        "src/stage2_summarize.py",
        "src/write_manifest.py",
        # environment record (re-checked in Stage 2; files rewritten only if changed)
        "outputs/environment/*",
        # held-out predictions, simulation draws, k-checks and fit records per model x season
        "outputs/folds/*",
        # stage 2 outputs (all files in outputs/stage2 except the manifest itself)
        "outputs/stage2/*",
    ],
    "stage3": [
        # deviations log (D16-D20 added in Stage 3) and entry point (Stage 3 steps added)
        "DEVIATIONS.md",
        "run_all",
        # code
        "src/stage3_style.py",
        "src/stage3_fig1_data.py",
        "src/stage3_figures_1to3.py",
        "src/stage3_common.R",
        "src/stage3_fit.R",
        "src/stage3_summarize.py",
        "src/stage3_figures_4_2026.py",
        "src/stage3_shared_lag_check.R",     # D20 software check, simulated data only
        "src/write_manifest.py",
        # environment record (re-checked; files rewritten only if changed)
        "outputs/environment/*",
        # Figures 1-4, the 2026 chart and their captions
        "outputs/figures/*",
        # Stage 3 sensitivity folds (S1 forward-in-time, S3 anomalies, S8 drought)
        "outputs/folds/S1_*",
        "outputs/folds/S3_*",
        "outputs/folds/S8_*",
        # 2026 final test fits and the reproducibility refits
        "outputs/stage3/final2026/*",
        "outputs/stage3/repro_folds/*",
        # stage 3 outputs (all files in outputs/stage3 except the manifest itself)
        "outputs/stage3/*",
    ],
    "stage3_v2": [
        # corrected run (DEVIATIONS.md D21): deviations log and entry point (v2 steps added)
        "DEVIATIONS.md",
        "run_all",
        # code (the v2 scripts reuse the Stage 2/3 code below, which is listed for completeness)
        "src/v2_lag_check.R",
        "src/v2_mechanics_test.R",
        "src/v2_common.R",
        "src/v2_fit.R",
        "src/v2_full_fit_checks.R",
        "src/v2_summarize_stage2.py",
        "src/v2_summarize_stage3.py",
        "src/v2_figures.py",
        "src/v2_compare.py",
        "src/stage2_common.R",
        "src/stage3_common.R",
        "src/stage2_summarize.py",
        "src/stage3_style.py",
        "src/stage3_figures_1to3.py",
        "src/stage3_figures_4_2026.py",
        "src/write_manifest.py",
        # environment record
        "outputs/environment/*",
        # corrected folds, Stage 2 summary and checks, figures
        "outputs/folds_v2/*",
        "outputs/stage2_v2/*",
        "outputs/figures_v2/*",
        # corrected 2026 test fits and reproducibility refit
        "outputs/stage3_v2/final2026/*",
        "outputs/stage3_v2/repro_folds/*",
        # corrected stage 3 outputs (all files in outputs/stage3_v2 except the manifest itself)
        "outputs/stage3_v2/*",
    ],
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(stage: str) -> None:
    out = MP / "outputs" / stage / "MANIFEST.txt"
    files: list[Path] = []
    for pat in STAGE_FILES[stage]:
        hits = sorted(MP.glob(pat)) if "*" in pat else [MP / pat]
        for p in hits:
            if p.resolve() == out.resolve() or p.is_dir():
                continue
            if not p.exists():
                raise SystemExit(f"missing expected file: {p.relative_to(MP)}")
            files.append(p)
    lines = [
        f"MANIFEST for {stage} - written {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "Paths relative to model_prediction/. Timestamps are last-modified, UTC.",
        "Not listed: .cache/ (tool caches: R temp dir, matplotlib font cache).",
        "",
        f"{'bytes':>10}  {'modified_utc':<25}  {'sha256':<64}  path",
    ]
    for p in files:
        st = p.stat()
        ts = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds")
        lines.append(f"{st.st_size:>10}  {ts:<25}  {sha256(p)}  "
                     f"{p.relative_to(MP).as_posix()}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(MP)} ({len(files)} files)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stage1")
