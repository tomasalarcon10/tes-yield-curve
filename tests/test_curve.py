import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import analysis as A  # noqa: E402
import curve as C  # noqa: E402
import data as D  # noqa: E402


def test_factors_reproduce_the_three_points():
    f = C.factors(12.46, 12.86, 13.11)
    for t, y in zip((1, 5, 10), (12.46, 12.86, 13.11)):
        assert C.ea(C.yield_at(f, t)) == pytest.approx(y, abs=1e-10)


def test_flat_curve_has_no_slope_or_curvature():
    f = C.factors(10, 10, 10)
    assert f[0] == pytest.approx(math.log(1.1)) and abs(f[1]) < 1e-12 and abs(f[2]) < 1e-12


def test_short_end_limit_and_forwards():
    f = [0.10, -0.03, 0.01]
    assert C.yield_at(f, 0.0) == pytest.approx(0.07)
    assert C.yield_at(f, 1e-9) == pytest.approx(0.07, abs=1e-8)
    # a forward from 0 to t is the zero rate to t
    assert C.forward(f, 0.0, 3.0) == pytest.approx(C.yield_at(f, 3.0))


def test_breakeven_is_fisher():
    assert C.breakeven(13.11, 6.90) == pytest.approx((1.1311 / 1.069 - 1) * 100)


def test_spike_filter_removes_isolated_jumps_only():
    idx = pd.date_range("2020-01-01", periods=60, freq="D")
    s = pd.Series(10.0 + np.linspace(0, 1, 60), index=idx)
    s.iloc[30] = 13.0
    out, dropped = D.clean(pd.DataFrame({"x": s}))
    assert dropped["x"] == 1 and np.isnan(out["x"].iloc[30])


def test_ols_newey_west_recovers_slope():
    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    r = A.ols_nw(2 + 0.5 * x + rng.normal(0, 0.1, 500), x, 12)
    assert r["beta"] == pytest.approx(0.5, abs=0.02) and r["t_beta"] > 50


@pytest.mark.skipif(not (ROOT / "outputs" / "metrics.json").exists(), reason="run src/report.py first")
def test_reported_numbers():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    t = m["tests"]
    assert t["breakeven"]["rmse_breakeven"] < t["breakeven"]["rmse_current_inflation"] < t["breakeven"]["rmse_target"]
    assert t["forward_rate"]["rmse_forward"] > t["forward_rate"]["rmse_random_walk"]
    assert abs(t["short_end"]["regression"]["t_beta_vs_1"]) < 2 and t["short_end"]["regression"]["t_beta"] > 2
