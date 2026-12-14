"""The LinkedIn animation: outputs/tes_curve_animation.mp4 (1920x1080, 30 fps).

The peso and UVR curves move month by month from 2003 to today; a side panel tracks the policy rate and inflation, and the
animation pauses on seven months with the numbers of that moment."""
from __future__ import annotations

import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import curve as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID, TEAL, ORANGE, RED = "#1F2430", "#5B6475", "#E3E7EE", "#00798C", "#D9822B", "#B3412E"
MATS = np.linspace(0.25, 15, 80)
PAUSES = ["2003-01", "2008-10", "2010-06", "2016-07", "2021-01", "2023-04", "LAST"]
SUB, HOLD, FPS = 4, 60, 30


def curve(f):
    return np.array([C.ea(C.yield_at(f, t)) for t in MATS])


def make(monthly, out=None):
    out = out or ROOT / "outputs" / "tes_curve_animation.mp4"
    m = monthly.dropna(subset=["cop_level"]).copy()
    keys = [str(p) for p in m.index]
    pauses = {keys[-1] if p == "LAST" else p for p in PAUSES}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 16})
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([0.06, 0.12, 0.56, 0.68])
    ax2 = fig.add_axes([0.69, 0.12, 0.28, 0.68])
    fig.text(0.06, 0.92, "How Colombia's TES curve has moved, 2003-2026", fontsize=34, weight="bold", color=INK)
    fig.text(0.06, 0.875, "Nelson-Siegel zero-coupon curves from Banco de la República data", fontsize=18, color=MUTED)
    date_txt = fig.text(0.06, 0.82, "", fontsize=28, weight="bold", color=TEAL)
    cap = fig.text(0.06, 0.035, "", fontsize=20, color=INK)
    for a in (ax, ax2):
        a.set_facecolor("white")
        a.grid(color=GRID)
        for s in a.spines.values():
            s.set_color(GRID)
    ax.set_xlim(0, 15)
    ax.set_ylim(-1, 18)
    ax.set_xlabel("Maturity (years)", color=MUTED)
    ax.set_ylabel("Yield (%)", color=MUTED)
    l_cop, = ax.plot([], [], color=TEAL, lw=4, label="Peso TES (nominal)")
    l_uvr, = ax.plot([], [], color=ORANGE, lw=4, label="UVR TES (real)")
    pts, = ax.plot([], [], "o", color=TEAL, ms=10)
    pol_pt, = ax.plot([], [], "D", color=RED, ms=14, label="Policy rate")
    ax.legend(loc="upper right", frameon=False, fontsize=16)
    t_all = m.index.to_timestamp()
    ax2.set_xlim(t_all.min(), t_all.max())
    ax2.set_ylim(0, 15)
    ax2.set_title("Policy rate and inflation (%)", color=INK, fontsize=18, loc="left")
    h_pol, = ax2.plot([], [], color=RED, lw=2.5, label="Policy rate")
    h_inf, = ax2.plot([], [], color=MUTED, lw=2.5, label="Inflation")
    ax2.legend(loc="upper right", frameon=False, fontsize=14)
    W, H = fig.canvas.get_width_height()
    tmp = Path(str(out).replace(".mp4", ".part.mp4"))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)

    def draw(fc, fu, pol, k, caption):
        l_cop.set_data(MATS, curve(fc))
        l_uvr.set_data(*((MATS, curve(fu)) if fu is not None else ([], [])))
        pts.set_data([1, 5, 10], [C.ea(C.yield_at(fc, t)) for t in (1, 5, 10)])
        pol_pt.set_data([0.05], [pol])
        h_pol.set_data(t_all[:k + 1], m["policy_rate"].values[:k + 1])
        h_inf.set_data(t_all[:k + 1], m["inflation"].values[:k + 1])
        cap.set_text(caption)
        fig.canvas.draw()
        p.stdin.write(fig.canvas.buffer_rgba().tobytes())

    rows = list(m.iterrows())
    for k, (per, r) in enumerate(rows):
        fc = np.array([r["cop_level"], r["cop_slope"], r["cop_curv"]])
        fu = None if pd.isna(r.get("uvr_level")) else np.array([r["uvr_level"], r["uvr_slope"], r["uvr_curv"]])
        date_txt.set_text(per.strftime("%B %Y"))
        nxt = rows[k + 1][1] if k + 1 < len(rows) else r
        fc2 = np.array([nxt["cop_level"], nxt["cop_slope"], nxt["cop_curv"]])
        fu2 = None if (fu is None or pd.isna(nxt.get("uvr_level"))) else np.array([nxt["uvr_level"], nxt["uvr_slope"], nxt["uvr_curv"]])
        if str(per) in pauses:
            c = (f"1-year {r['cop_1y']:.1f}%, 10-year {r['cop_10y']:.1f}%  |  policy rate {r['policy_rate']:.2f}%  |  "
                 f"inflation {r['inflation']:.1f}%  |  1-year breakeven {r['be_1y']:.1f}%" if not pd.isna(r.get("be_1y")) else
                 f"1-year {r['cop_1y']:.1f}%, 10-year {r['cop_10y']:.1f}%  |  policy rate {r['policy_rate']:.2f}%  |  inflation {r['inflation']:.1f}%")
            for _ in range(HOLD):
                draw(fc, fu, r["policy_rate"], k, c)
        for s in range(SUB):
            w = s / SUB
            draw(fc * (1 - w) + fc2 * w, None if fu is None or fu2 is None else fu * (1 - w) + fu2 * w,
                 r["policy_rate"] * (1 - w) + nxt["policy_rate"] * w, k, "")
    for _ in range(FPS * 2):
        draw(fc, fu, r["policy_rate"], k, "Data: Banco de la República (TES zero-coupon curve, policy rate, CPI)  |  github.com/tomasalarcon10/tes-yield-curve")
    p.stdin.close()
    p.wait()
    tmp.replace(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    import analysis as A
    import data as D
    tes, infl, target, pol = D.load()
    d = A.daily(tes)
    monthly = A.tests(d, infl, target, pol)["monthly"]
    print(make(monthly))
