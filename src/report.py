"""python src/report.py -> outputs/metrics.json, outputs/curves.json (for the app), the app, parity cases and charts."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import analysis as A
import curve as C
import data as D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    return o


def run():
    raw = pd.DataFrame(D.series("banrep_tes_zero_coupon.json.gz")).sort_index()
    _, dropped = D.clean(raw)
    tes, infl, target, pol = D.load()
    d = A.daily(tes)
    t = A.tests(d, infl, target, pol)
    monthly = t.pop("monthly")
    last = d.dropna(subset=["cop_level", "uvr_level"]).iloc[-1]
    f_cop = [last["cop_level"], last["cop_slope"], last["cop_curv"]]
    f_uvr = [last["uvr_level"], last["uvr_slope"], last["uvr_curv"]]
    path = [{"in_years": k, "one_year_rate": C.ea(C.forward(f_cop, k, k + 1))} for k in range(0, 10)]
    now = {"date": last.name.strftime("%Y-%m-%d"), "cop": {m: float(last[f"cop_{m}"]) for m in ("1y", "5y", "10y")},
           "uvr": {m: float(last[f"uvr_{m}"]) for m in ("1y", "5y", "10y")}, "factors_cop": f_cop, "factors_uvr": f_uvr,
           "breakeven": {k: float(last[f"be_{k}"]) for k in ("1y", "5y", "10y", "5y5y")}, "fwd_1y1y": float(last["cop_fwd_1y1y"]),
           "policy_rate": float(pol.iloc[-1]), "policy_date": pol.index[-1].strftime("%Y-%m-%d"), "inflation": float(infl.iloc[-1]),
           "inflation_month": infl.index[-1].strftime("%Y-%m"), "target": float(target.dropna().iloc[-1]), "one_year_rate_path": path}
    hist = {"level": {"mean": float(d["cop_level"].mean() * 100), "min": float(d["cop_level"].min() * 100), "max": float(d["cop_level"].max() * 100)},
            "slope_10y_1y": {"mean": float((d["cop_10y"] - d["cop_1y"]).mean()), "share_inverted_days": float(((d["cop_10y"] - d["cop_1y"]) < 0).mean())},
            "breakeven_10y": {"mean": float(d["be_10y"].mean()), "min": float(d["be_10y"].min()), "max": float(d["be_10y"].max())}}
    metrics = {"data": {"days": int(tes.dropna(how="all").shape[0]), "first": tes.index.min().strftime("%Y-%m-%d"), "last": tes.index.max().strftime("%Y-%m-%d"),
                        "days_with_both_curves": int(d.dropna(subset=["be_1y"]).shape[0]), "spikes_removed": dropped, "lambda": C.LAMBDA},
               "now": now, "history": hist, "episodes": A.episodes(d, pol), "tests": t}
    # compact monthly table for the app: the six yields, policy rate and inflation at each month end
    mm = monthly[["cop_1y", "cop_5y", "cop_10y", "uvr_1y", "uvr_5y", "uvr_10y", "policy_rate", "inflation"]]
    app = {"months": [str(p) for p in mm.index], **{c: [None if pd.isna(v) else round(float(v), 4) for v in mm[c]] for c in mm.columns},
           "lambda": C.LAMBDA}
    return clean(metrics), app, d, monthly, pol, infl


if __name__ == "__main__":
    import anim
    import build_app
    import charts
    import parity
    OUT.mkdir(exist_ok=True)
    m, app, d, monthly, pol, infl = run()
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1))
    (OUT / "curves.json").write_text(json.dumps(app))
    parity.write(app)
    build_app.build(app, m)
    charts.make(m, d, monthly, pol, infl)
    print(json.dumps(m["now"], indent=1)[:1200])
