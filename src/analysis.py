"""History of the curve and three tests of what it anticipated."""
from __future__ import annotations

import numpy as np
import pandas as pd

import curve as C


def newey_west_t(x, lags):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    m = x.mean()
    e = x - m
    v = e @ e / n
    for L in range(1, lags + 1):
        v += 2 * (1 - L / (lags + 1)) * (e[L:] @ e[:-L]) / n
    return float(m), float(m / np.sqrt(v / n)), n


def ols_nw(y, x, lags):
    """Slope and Newey-West t of y on x with a constant."""
    ok = ~(np.isnan(y) | np.isnan(x))
    y, x = y[ok], x[ok]
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    n = len(y)
    S = (X * e[:, None]).T @ (X * e[:, None]) / n
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None]) / n
        S += w * (G + G.T)
    Q = np.linalg.inv(X.T @ X / n)
    V = Q @ S @ Q / n
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return {"alpha": float(b[0]), "beta": float(b[1]), "t_beta": float(b[1] / np.sqrt(V[1, 1])), "t_beta_vs_1": float((b[1] - 1) / np.sqrt(V[1, 1])),
            "r2": float(r2), "n": int(n)}


def daily(tes):
    """Factors and derived curve points for every day."""
    rows = []
    for d, r in tes.iterrows():
        o = {"date": d}
        for k in ("cop", "uvr"):
            y = [r[f"{k}_1y"], r[f"{k}_5y"], r[f"{k}_10y"]]
            if any(np.isnan(v) for v in y):
                continue
            f = C.factors(*y)
            o[f"{k}_level"], o[f"{k}_slope"], o[f"{k}_curv"] = f
            o[f"{k}_2y"] = C.ea(C.yield_at(f, 2.0))
            o[f"{k}_fwd_1y1y"] = C.ea(C.forward(f, 1.0, 2.0))
            o[f"{k}_fwd_5y5y"] = C.ea(C.forward(f, 5.0, 10.0))
        if "uvr_level" in o and "cop_level" in o:
            for m in ("1y", "5y", "10y"):
                o[f"be_{m}"] = C.breakeven(r[f"cop_{m}"], r[f"uvr_{m}"])
            o["be_5y5y"] = C.breakeven(o["cop_fwd_5y5y"], o["uvr_fwd_5y5y"])
        rows.append(o)
    return pd.DataFrame(rows).set_index("date").join(tes)


def month_end(df):
    return df.groupby(df.index.to_period("M")).tail(1).set_index(df.groupby(df.index.to_period("M")).tail(1).index.to_period("M"))


def tests(d, infl, target, pol):
    m = month_end(d)
    infl_m = infl.groupby(infl.index.to_period("M")).last()
    pol_m = pol.groupby(pol.index.to_period("M")).last()
    m = m.join(infl_m.rename("inflation")).join(pol_m.rename("policy_rate"))
    m["inflation_12m_later"] = m["inflation"].shift(-12)
    m["cop_1y_12m_later"] = m["cop_1y"].shift(-12)
    m["policy_12m_later"] = m["policy_rate"].shift(-12)
    out = {}
    # 1. Did the 1y1y forward forecast the 1-year rate a year later?
    x = m.dropna(subset=["cop_1y_12m_later", "cop_fwd_1y1y"])
    err_f = x["cop_1y_12m_later"] - x["cop_fwd_1y1y"]
    err_rw = x["cop_1y_12m_later"] - x["cop_1y"]
    out["forward_rate"] = {"months": len(x), "mean_error_forward": float(err_f.mean()), "rmse_forward": float(np.sqrt((err_f ** 2).mean())),
                           "rmse_random_walk": float(np.sqrt((err_rw ** 2).mean())),
                           "fama_bliss": ols_nw((x["cop_1y_12m_later"] - x["cop_1y"]).values, (x["cop_fwd_1y1y"] - x["cop_1y"]).values, 12)}
    # 2. Did the 1-year breakeven forecast inflation a year later?
    x = m.dropna(subset=["inflation_12m_later", "be_1y", "inflation"])
    tgt = x.index.to_timestamp().map(lambda t: 3.0)
    e_be = x["inflation_12m_later"] - x["be_1y"]
    e_rw = x["inflation_12m_later"] - x["inflation"]
    e_tg = x["inflation_12m_later"] - np.array(tgt, float)
    out["breakeven"] = {"months": len(x), "mean_error": float(e_be.mean()), "rmse_breakeven": float(np.sqrt((e_be ** 2).mean())),
                        "rmse_current_inflation": float(np.sqrt((e_rw ** 2).mean())), "rmse_target": float(np.sqrt((e_tg ** 2).mean())),
                        "regression": ols_nw(x["inflation_12m_later"].values, x["be_1y"].values, 12),
                        "first_month": str(x.index.min()), "last_month": str(x.index.max())}
    # 3. Did the slope anticipate the central bank?
    x = m.dropna(subset=["policy_12m_later", "cop_slope", "policy_rate"])
    slope = (x["cop_10y"] - x["cop_1y"]).values
    dpol = (x["policy_12m_later"] - x["policy_rate"]).values
    inv = slope < 0
    out["slope"] = {"months": len(x), "regression": ols_nw(dpol, slope, 12),
                    "inverted_months": int(inv.sum()), "cut_after_inversion": float((dpol[inv] < 0).mean()) if inv.any() else None,
                    "mean_change_after_inversion": float(dpol[inv].mean()) if inv.any() else None,
                    "mean_change_when_steep": float(dpol[slope > np.percentile(slope, 75)].mean())}
    # 4. Did the 1-year yield's gap to the policy rate anticipate the next 12 months of policy?
    x = m.dropna(subset=["policy_12m_later", "cop_1y", "policy_rate"])
    gap = (x["cop_1y"] - x["policy_rate"]).values
    dpol = (x["policy_12m_later"] - x["policy_rate"]).values
    out["short_end"] = {"months": len(x), "regression": ols_nw(dpol, gap, 12),
                        "direction_hit_rate": float(np.mean(np.sign(gap[np.abs(gap) > 0.5]) == np.sign(dpol[np.abs(gap) > 0.5]))),
                        "months_with_clear_signal": int((np.abs(gap) > 0.5).sum())}
    out["monthly"] = m
    return out


def episodes(d, pol):
    """Dates worth naming in the animation and the README."""
    cop = d[["cop_1y", "cop_5y", "cop_10y"]].dropna()
    slope = cop["cop_10y"] - cop["cop_1y"]
    ev = {"start": cop.index.min(), "highest_10y": cop["cop_10y"].idxmax(), "lowest_1y": cop["cop_1y"].idxmin(),
          "most_inverted": slope.idxmin(), "steepest": slope.idxmax(), "latest": cop.index.max()}
    return {k: {"date": v.strftime("%Y-%m-%d"), "cop_1y": float(cop.loc[v, "cop_1y"]), "cop_5y": float(cop.loc[v, "cop_5y"]),
                "cop_10y": float(cop.loc[v, "cop_10y"]), "policy_rate": float(pol[:v].iloc[-1]) if len(pol[:v]) else None} for k, v in ev.items()}
