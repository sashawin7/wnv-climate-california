"""Stage 3, Figure 1 data: correlation of weekly incidence with lagged weather, raw and
after removing each county's normal seasonal pattern (ANALYSIS_PLAN.md section 8;
DEVIATIONS.md D18). Uses no model fits.

Seasons 2006-2025 only (2026 rows are dropped by year before any case value is used),
weeks 22-44, the 11 highest-burden counties of Q4 (DEVIATIONS.md D6).

Writes outputs/stage3/fig1_correlations_by_county.csv and fig1_correlations_summary.csv.
Usage: python src/stage3_fig1_data.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MP = Path(__file__).resolve().parent.parent
ROOT = MP.parent
DATA = ROOT / "data" / "processed" / "ca_wnv_weather_weekly.csv"
OUT = MP / "outputs" / "stage3"
TOP11 = ["Los Angeles", "Orange", "Kern", "Stanislaus", "Riverside", "Fresno", "Butte",
         "San Bernardino", "Sacramento", "Tulare", "San Joaquin"]
SEASONS = range(2006, 2026)
WK_LO, WK_HI, MAXLAG = 22, 44, 16
VARS = {"tavg": "Temperature", "hum": "Humidity", "lprc": "Precipitation"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["county", "mmwr_year", "mmwr_week", "tavg", "sph", "prcp_total", "wnv_cases",
            "population"]
    d = pd.read_csv(DATA, usecols=cols)
    d = d[d["mmwr_year"].isin(SEASONS)]                       # no 2026 rows used
    d = d[d["county"].isin(TOP11) & d["mmwr_week"].between(WK_LO - MAXLAG, WK_HI)].copy()
    assert d["county"].nunique() == 11 and d["mmwr_year"].nunique() == 20
    d["hum"] = d["sph"] * 1000
    d["lprc"] = np.log1p(d["prcp_total"])
    d["inc"] = d["wnv_cases"] / d["population"] * 1e5
    # each county's normal seasonal pattern: its 2006-2025 mean for that MMWR week
    for v in list(VARS) + ["inc"]:
        d[f"{v}_anom"] = d[v] - d.groupby(["county", "mmwr_week"])[v].transform("mean")
    key = ["county", "mmwr_year", "mmwr_week"]
    on = d[d["mmwr_week"].between(WK_LO, WK_HI)][key + ["inc", "inc_anom"]]
    assert len(on) == 11 * 20 * 23
    rows = []
    for L in range(MAXLAG + 1):
        w = d[key + list(VARS) + [f"{v}_anom" for v in VARS]].copy()
        w["mmwr_week"] = w["mmwr_week"] + L          # weather from L weeks before
        m = on.merge(w, on=key, how="left", validate="one_to_one")
        assert not m.isna().any().any()
        for c, g in m.groupby("county"):
            assert len(g) == 460
            for v, name in VARS.items():
                rows.append({"variable": name, "lag": L, "county": c,
                             "raw": g["inc"].corr(g[v]),
                             "deseasonalized": g["inc_anom"].corr(g[f"{v}_anom"])})
    byc = pd.DataFrame(rows)
    byc.to_csv(OUT / "fig1_correlations_by_county.csv", index=False)
    summ = (byc.melt(id_vars=["variable", "lag", "county"], var_name="version",
                     value_name="r")
               .groupby(["variable", "version", "lag"])["r"]
               .agg(mean="mean", q25=lambda s: s.quantile(0.25),
                    q75=lambda s: s.quantile(0.75), min="min", max="max")
               .reset_index())
    summ.to_csv(OUT / "fig1_correlations_summary.csv", index=False)
    print(summ.pivot_table(index=["variable", "lag"], columns="version", values="mean")
              .round(3).to_string())


if __name__ == "__main__":
    main()
