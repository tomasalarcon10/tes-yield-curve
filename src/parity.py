"""Cases for tests/parity_test.js: factors, curve points, forwards and breakevens for every month, from Python."""
from __future__ import annotations

import json
from pathlib import Path

import curve as C

ROOT = Path(__file__).resolve().parents[1]
GRID = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 15]


def write(app):
    cases = []
    for k, mth in enumerate(app["months"]):
        row = {"month": mth}
        for c in ("cop", "uvr"):
            y = [app[f"{c}_1y"][k], app[f"{c}_5y"][k], app[f"{c}_10y"][k]]
            if any(v is None for v in y):
                continue
            f = C.factors(*y)
            row[c] = {"factors": f, "curve": [C.ea(C.yield_at(f, t)) for t in GRID], "fwd": [C.ea(C.forward(f, t, t + 1)) for t in range(10)]}
        if "cop" in row and "uvr" in row:
            row["be"] = [C.breakeven(app[f"cop_{m}"][k], app[f"uvr_{m}"][k]) for m in ("1y", "5y", "10y")]
        cases.append(row)
    (ROOT / "outputs" / "parity_cases.json").write_text(json.dumps({"grid": GRID, "cases": cases}))
    return len(cases)
