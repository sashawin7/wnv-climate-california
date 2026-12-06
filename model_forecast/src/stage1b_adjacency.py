"""Stage 1b: county adjacency with the approved 100 m tolerance (STAGE1_PROPOSAL.md Q3, §4.1).

Reads only ../data/raw/ca_counties.gpkg (no case data). Two counties are neighbours if their
boundaries come within 100 m of each other, in California Albers (EPSG:3310). Writes
outputs/stage1b/adjacency.csv (one row per direction) and adjacency_log.txt. The strict-rule
file outputs/stage1/adjacency.csv is left unchanged as a record.
"""
import hashlib
from pathlib import Path

import geopandas as gpd
import pandas as pd

MF = Path(__file__).resolve().parent.parent
ROOT = MF.parent
SHAPES = ROOT / "data" / "raw" / "ca_counties.gpkg"
OUT = MF / "outputs" / "stage1b"
OUT.mkdir(parents=True, exist_ok=True)
TOL_M = 100


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    g = gpd.read_file(SHAPES).to_crs(3310).set_index("county").sort_index()
    counties = list(g.index)
    geoms = g.geometry
    near = {c: set() for c in counties}
    for i, a in enumerate(counties):
        for b in counties[i + 1:]:
            if geoms[a].distance(geoms[b]) <= TOL_M:          # symmetric by construction
                near[a].add(b)
                near[b].add(a)
    strict = pd.read_csv(MF / "outputs" / "stage1" / "adjacency.csv")
    strict_set = set(map(tuple, strict[["county", "neighbour"]].values))
    rows = sorted((c, o) for c in counties for o in near[c])
    pd.DataFrame(rows, columns=["county", "neighbour"]).to_csv(OUT / "adjacency.csv", index=False)

    added = sorted({tuple(sorted(r)) for r in set(rows) - strict_set})
    removed = sorted({tuple(sorted(r)) for r in strict_set - set(rows)})
    deg = pd.Series({c: len(near[c]) for c in counties})
    seen, todo = set(), [counties[0]]
    while todo:
        c = todo.pop()
        if c not in seen:
            seen.add(c)
            todo += list(near[c])
    lines = [
        f"Source: {SHAPES.relative_to(ROOT).as_posix()}  SHA-256 {sha256(SHAPES)}",
        f"Rule: boundaries within {TOL_M} m (EPSG:3310)",
        f"Counties: {len(counties)}",
        f"Rows (one per direction): {len(rows)}; unordered pairs: {len(rows) // 2}",
        f"Strict-rule rows (outputs/stage1/adjacency.csv): {len(strict_set)}",
        f"Pairs added vs strict: {added}",
        f"Pairs removed vs strict: {removed}",
        f"Neighbours per county: min {deg.min()}, median {deg.median():.0f}, max {deg.max()}",
        f"Counties with no neighbour: {int((deg == 0).sum())}",
        f"Graph connected: {len(seen) == len(counties)}",
    ]
    (OUT / "adjacency_log.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
