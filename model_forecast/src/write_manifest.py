"""Write outputs/<stage>/MANIFEST.txt: the files of that stage with size, last-modified time
(UTC) and SHA-256.  Usage: python src/write_manifest.py stage1"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

MF = Path(__file__).resolve().parent.parent
STAGE_FILES = {
    "stage1": ["ANALYSIS_PLAN.md", "STAGE1_PROPOSAL.md", "DEVIATIONS.md", "README.md",
               "run_all", "src/stage1_data_review.py", "src/stage1_timed_fit_gam.R",
               "src/write_manifest.py", "outputs/environment/*", "outputs/stage1/*"],
    "stage2": ["ANALYSIS_PLAN.md", "ANALYSIS_PLAN_frozen_2026-12-06.md", "STAGE1_PROPOSAL.md",
               "DEVIATIONS.md", "README.md", "HANDOFF.md", "run_all", "src/stage1b_common.R",
               "src/stage2_*.R", "src/stage2_*.py", "src/stage2_launch.ps1",
               "src/write_manifest.py", "outputs/stage1b/adjacency.csv",
               "outputs/environment/*", "outputs/stage2/*", "outputs/stage2/folds/*/*"],
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main(stage: str) -> None:
    out = MF / "outputs" / stage / "MANIFEST.txt"
    files = []
    for pat in STAGE_FILES[stage]:
        for p in (sorted(MF.glob(pat)) if "*" in pat else [MF / pat]):
            if p.resolve() == out.resolve() or p.is_dir():
                continue
            if not p.exists():
                raise SystemExit(f"missing expected file: {p.relative_to(MF)}")
            files.append(p)
    lines = [f"MANIFEST for {stage} - written "
             f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}",
             "Paths relative to model_forecast/. Not listed: .cache/ (tool caches).", "",
             f"{'bytes':>10}  {'modified_utc':<25}  {'sha256':<64}  path"]
    for p in files:
        st = p.stat()
        ts = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds")
        lines.append(f"{st.st_size:>10}  {ts:<25}  {sha256(p)}  {p.relative_to(MF).as_posix()}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(MF)} ({len(files)} files)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stage1")
