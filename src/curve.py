"""Nelson-Siegel curves from Banco de la República's TES zero-coupon yields, and what they imply.

BanRep estimates the TES curve with Nelson and Siegel (1987) and publishes three points of it every day (1, 5 and 10
years), for nominal TES (pesos) and inflation-linked TES (UVR). Three points pin down the three Nelson-Siegel factors
exactly once the decay is fixed, so each day's curve is recovered as level, slope and curvature (Diebold and Li, 2006,
parameterization). app/engine.js repeats factors(), yield_at() and forward(); tests/parity_test.js checks they agree.
"""
from __future__ import annotations

import math

LAMBDA = 0.7308   # per year: Diebold and Li's 0.0609 per month, curvature loading peaks at 2.5 years
MATS = (1.0, 5.0, 10.0)


def loadings(t, lam=LAMBDA):
    x = lam * t
    if x == 0:
        return 1.0, 1.0, 0.0   # limit as maturity -> 0: the instantaneous rate is level + slope
    l1 = (1 - math.exp(-x)) / x
    return 1.0, l1, l1 - math.exp(-x)


def cc(y):
    """Effective annual yield in % -> continuously compounded rate (decimal)."""
    return math.log(1 + y / 100)


def ea(r):
    """Continuously compounded rate (decimal) -> effective annual yield in %."""
    return (math.exp(r) - 1) * 100


def solve3(A, b):
    """3x3 linear system by Gaussian elimination with partial pivoting (written out so the JavaScript twin matches)."""
    M = [list(A[i]) + [b[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(c + 1, 3):
            f = M[r][c] / M[c][c]
            for k in range(c, 4):
                M[r][k] -= f * M[c][k]
    x = [0.0, 0.0, 0.0]
    for r in (2, 1, 0):
        s = M[r][3]
        for k in range(r + 1, 3):
            s -= M[r][k] * x[k]
        x[r] = s / M[r][r]
    return x


def factors(y1, y5, y10, lam=LAMBDA):
    """Level, slope, curvature (continuously compounded, decimal) that reproduce the three published yields."""
    A = [loadings(t, lam) for t in MATS]
    return solve3(A, [cc(y1), cc(y5), cc(y10)])


def yield_at(f, t, lam=LAMBDA):
    a, b, c = loadings(t, lam)
    return f[0] * a + f[1] * b + f[2] * c


def forward(f, t1, t2, lam=LAMBDA):
    """Continuously compounded forward rate between t1 and t2 years."""
    return (yield_at(f, t2, lam) * t2 - yield_at(f, t1, lam) * t1) / (t2 - t1)


def breakeven(nominal, real):
    """Breakeven inflation (%, effective annual) from nominal and real effective yields (%)."""
    return ((1 + nominal / 100) / (1 + real / 100) - 1) * 100
