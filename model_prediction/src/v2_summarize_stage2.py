"""Corrected run (v2): Stage 2 scoring, bootstrap, rules R1-R4 and checks C1-C7 (DEVIATIONS.md D21).

Runs src/stage2_summarize.py UNCHANGED (same scores, bootstrap, rules, checks, tables and
charts) with only two things redirected:
  - outputs go to outputs/stage2_v2/ instead of outputs/stage2/;
  - fold files are read from outputs/folds_v2/ (weather models, refitted with separate
    lag-matrix copies), except the models with no lag matrix (S, S2_S), which are read from
    their original files in outputs/folds/ (D21).

Usage: python src/v2_summarize_stage2.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

import stage2_summarize as s2

MP = Path(__file__).resolve().parent.parent
ORIG = MP / "outputs" / "folds"
V2 = MP / "outputs" / "folds_v2"
REUSED = {"S", "S1_S", "S2_S"}          # no te() term, so no lag matrix (checked in v2_common.R)


def folder(model: str) -> Path:
    return ORIG if model in REUSED else V2


def fold_complete(model: str, season: int) -> bool:
    b = folder(model) / f"{model}_{season}"
    return all(Path(f"{b}{s}").exists()
               for s in (".csv", "_statewide_draws.csv", "_fit.csv", "_kcheck.csv"))


def load_models(models: list[str], require: bool) -> dict:
    """stage2_summarize.load_models, reading each model from its folder."""
    preds, fits, kcs, draws = [], [], [], {}
    for m in models:
        for y in s2.SEASONS:
            if not fold_complete(m, y):
                failed = (folder(m) / f"{m}_{y}_FAILED.txt").exists()
                if require:
                    raise SystemExit(f"INCOMPLETE: fold {m} {y} {'failed C1 (recorded)' if failed else 'missing'}")
                continue
            b = folder(m) / f"{m}_{y}"
            p = pd.read_csv(f"{b}.csv")
            p["model"] = m
            preds.append(p)
            fits.append(pd.read_csv(f"{b}_fit.csv"))
            kcs.append(pd.read_csv(f"{b}_kcheck.csv"))
            draws[(m, y)] = pd.read_csv(f"{b}_statewide_draws.csv").set_index("week")
    if not preds:
        return {}
    return {"pred": pd.concat(preds, ignore_index=True),
            "fit": pd.concat(fits, ignore_index=True),
            "kcheck": pd.concat(kcs, ignore_index=True), "draws": draws}


s2.OUT = MP / "outputs" / "stage2_v2"
s2.FOLDS = V2
s2.fold_complete = fold_complete
s2.load_models = load_models

if __name__ == "__main__":
    s2.say("CORRECTED RUN (v2, DEVIATIONS.md D21): weather models refitted with a separate copy of "
           "the lag matrix for each te() term; S and S2_S reused from outputs/folds/ (no lag matrix).")
    s2.main()
