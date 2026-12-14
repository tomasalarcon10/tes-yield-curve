"""Reads the Banco de la República series saved in data/ (src/fetch.py downloads them again)."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IDS = {15272: "cop_1y", 15273: "cop_5y", 15274: "cop_10y", 15275: "uvr_1y", 15276: "uvr_5y", 15277: "uvr_10y",
       15270: "inflation", 853: "target", 59: "policy_rate"}


def series(name):
    x = json.load(gzip.open(ROOT / "data" / name, "rt"))
    out = {}
    for s in x["SERIES"]:
        if s["id"] in IDS:
            d = pd.DataFrame(s["data"], columns=["ms", "v"]).dropna()
            idx = pd.to_datetime(d["ms"], unit="ms", utc=True).dt.tz_convert("America/Bogota").dt.tz_localize(None).dt.normalize()
            out[IDS[s["id"]]] = pd.Series(d["v"].values, index=idx).groupby(level=0).last()
    return out


def clean(tes, window=21, tol=1.0):
    """Drop isolated spikes: a daily value more than `tol` points from the centred 21-day median of its own series.
    Returns the cleaned table and how many points each series lost."""
    out, dropped = tes.copy(), {}
    for c in tes.columns:
        s = tes[c].dropna()
        med = s.rolling(window, center=True, min_periods=5).median()
        bad = (s - med).abs() > tol
        out.loc[bad[bad].index, c] = float("nan")
        dropped[c] = int(bad.sum())
    return out, dropped


def load():
    tes = pd.DataFrame(series("banrep_tes_zero_coupon.json.gz")).sort_index()
    tes, _ = clean(tes)
    infl = series("banrep_inflation.json.gz")
    pol = series("banrep_policy_rate.json.gz")["policy_rate"].sort_index()
    return tes, infl["inflation"].sort_index(), infl["target"].sort_index(), pol
