"""README charts: PNG (kaleido) and interactive HTML, including the animated curve."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import curve as C

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"
MATS = np.round(np.linspace(0.25, 15, 60), 4)


def style(fig, title, subtitle=None, h=560, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig


def save(fig, name, png=True):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    if png:
        fig.write_image(OUT / f"{name}.png", scale=2)


def curve_points(f):
    return [C.ea(C.yield_at(f, t)) for t in MATS]


def factors_chart(d, pol):
    x = d.dropna(subset=["cop_level"])
    fig = make_subplots(3, 1, shared_xaxes=True, subplot_titles=("Level: the long-run rate", "Slope: short minus long (negative = upward-sloping curve)", "Curvature: the hump"),
                        vertical_spacing=0.08)
    fig.add_scatter(x=x.index, y=x["cop_level"] * 100, line=dict(color=TEAL, width=1.5), name="Level", row=1, col=1)
    fig.add_scatter(x=pol.index, y=pol.values, line=dict(color=INK, width=1.5, dash="dot"), name="Policy rate", row=1, col=1)
    fig.add_scatter(x=x.index, y=x["cop_slope"] * 100, line=dict(color=ORANGE, width=1.5), name="Slope", row=2, col=1)
    fig.add_scatter(x=x.index, y=x["cop_curv"] * 100, line=dict(color=MUTED, width=1.5), name="Curvature", row=3, col=1)
    fig.update_xaxes(range=[x.index.min(), x.index.max()])
    style(fig, "Twenty-four years of the TES curve in three numbers", "Nelson-Siegel factors of the peso curve (%), daily; dotted line = Banco de la República's policy rate", h=760, w=1100)
    fig.update_layout(legend=dict(orientation="h", y=-0.06))
    save(fig, "factors")


def surface(monthly):
    rows, dates = [], []
    for p, r in monthly.iterrows():
        if pd.isna(r["cop_level"]):
            continue
        rows.append(curve_points([r["cop_level"], r["cop_slope"], r["cop_curv"]]))
        dates.append(p.year + (p.month - 0.5) / 12)
    fig = go.Figure(go.Surface(x=MATS, y=dates, z=rows, colorscale=[[0, LIGHT], [0.5, "#EDE6DD"], [1, RED]], colorbar=dict(title="%"),
                               hovertemplate="%{y:.1f}<br>%{x:.1f} years: %{z:.2f}%<extra></extra>"))
    style(fig, "The peso TES curve, month by month since 2003", "Nelson-Siegel zero-coupon yield (%) by maturity and date", h=700)
    fig.update_layout(scene=dict(xaxis_title="Maturity (years)", yaxis_title="Year", zaxis_title="Yield (%)", aspectmode="manual",
                                 aspectratio=dict(x=0.8, y=1.8, z=0.7), camera=dict(eye=dict(x=-1.9, y=-1.2, z=0.9))),
                      margin=dict(t=90, b=10))
    save(fig, "curve_surface_3d")


def breakeven_chart(monthly):
    x = monthly.dropna(subset=["be_1y"])
    t = x.index.to_timestamp()
    fig = go.Figure()
    fig.add_scatter(x=t, y=x["be_1y"], line=dict(color=TEAL, width=2.5), name="1-year breakeven: what TES priced")
    fig.add_scatter(x=t, y=x["inflation_12m_later"], line=dict(color=ORANGE, width=2.5), name="Inflation 12 months later: what happened")
    fig.add_scatter(x=t, y=[3.0] * len(t), line=dict(color=MUTED, dash="dot"), name="Target (3%)")
    style(fig, "Did the TES market see inflation coming?", "1-year breakeven inflation (nominal vs UVR TES) against annual CPI inflation one year later, monthly", h=500, w=1100)
    fig.update_layout(legend=dict(orientation="h", y=-0.15))
    fig.update_yaxes(title="%")
    save(fig, "breakeven_vs_inflation")


def short_end_chart(monthly, reg):
    x = monthly.dropna(subset=["policy_12m_later", "cop_1y", "policy_rate"])
    gap = x["cop_1y"] - x["policy_rate"]
    dp = x["policy_12m_later"] - x["policy_rate"]
    fig = go.Figure()
    fig.add_scatter(x=gap, y=dp, mode="markers", marker=dict(color=TEAL, size=7, opacity=0.6), text=[str(p) for p in x.index],
                    hovertemplate="%{text}<br>gap %{x:.2f}<br>next 12m %{y:.2f}<extra></extra>", name="Months")
    g = np.linspace(gap.min(), gap.max(), 50)
    fig.add_scatter(x=g, y=reg["alpha"] + reg["beta"] * g, line=dict(color=INK, width=2), name=f"Fit: slope {reg['beta']:.2f}, R² {reg['r2']:.2f}")
    style(fig, "The 1-year TES anticipates the central bank", "Monthly, 2003-2025: 1-year yield minus the policy rate (x) against the change in the policy rate over the next 12 months (y), percentage points", h=520)
    fig.update_xaxes(title="1-year TES minus policy rate (pts)", zeroline=True, zerolinecolor=MUTED)
    fig.update_yaxes(title="Policy rate change, next 12 months (pts)", zeroline=True, zerolinecolor=MUTED)
    fig.update_layout(legend=dict(orientation="h", y=-0.18))
    save(fig, "short_end_vs_policy")


def today_chart(m):
    n = m["now"]
    fig = go.Figure()
    fig.add_scatter(x=MATS, y=curve_points(n["factors_cop"]), line=dict(color=TEAL, width=3), name="Peso TES (nominal)")
    fig.add_scatter(x=[1, 5, 10], y=[n["cop"][k] for k in ("1y", "5y", "10y")], mode="markers", marker=dict(color=TEAL, size=10), showlegend=False)
    fig.add_scatter(x=MATS, y=curve_points(n["factors_uvr"]), line=dict(color=ORANGE, width=3), name="UVR TES (real)")
    fig.add_scatter(x=[1, 5, 10], y=[n["uvr"][k] for k in ("1y", "5y", "10y")], mode="markers", marker=dict(color=ORANGE, size=10), showlegend=False)
    fig.add_scatter(x=[p["in_years"] + 0.5 for p in n["one_year_rate_path"]], y=[p["one_year_rate"] for p in n["one_year_rate_path"]], mode="lines+markers",
                    line=dict(color=INK, dash="dot"), name="1-year rate the curve implies, year by year (forwards)")
    fig.add_scatter(x=[0], y=[n["policy_rate"]], mode="markers", marker=dict(color=RED, size=12, symbol="diamond"), name=f"Policy rate {n['policy_rate']:.2f}%")
    style(fig, f"The curve on {n['date']}", f"Breakeven inflation: {n['breakeven']['1y']:.1f}% at 1 year, {n['breakeven']['5y']:.1f}% at 5, {n['breakeven']['5y5y']:.1f}% for 5 years in 5; inflation is {n['inflation']:.2f}%, target {n['target']:.0f}%", h=520)
    fig.update_xaxes(title="Maturity (years)")
    fig.update_yaxes(title="%")
    fig.update_layout(legend=dict(orientation="h", y=-0.18))
    save(fig, "curve_today")


def animated(monthly):
    """Interactive animation (HTML only): one frame per month."""
    frames, labels = [], []
    for p, r in monthly.iterrows():
        if pd.isna(r["cop_level"]):
            continue
        cop = curve_points([r["cop_level"], r["cop_slope"], r["cop_curv"]])
        uvr = curve_points([r["uvr_level"], r["uvr_slope"], r["uvr_curv"]]) if not pd.isna(r.get("uvr_level")) else [None] * len(MATS)
        frames.append(go.Frame(name=str(p), data=[go.Scatter(x=MATS, y=cop), go.Scatter(x=MATS, y=uvr), go.Scatter(x=[0], y=[r["policy_rate"]])],
                               layout=go.Layout(title_text=f"<b>TES curve, {p.strftime('%B %Y')}</b>")))
        labels.append(str(p))
    f0 = frames[0].data
    fig = go.Figure(data=[go.Scatter(x=MATS, y=f0[0].y, line=dict(color=TEAL, width=3), name="Peso TES"),
                          go.Scatter(x=MATS, y=f0[1].y, line=dict(color=ORANGE, width=3), name="UVR TES (real)"),
                          go.Scatter(x=[0], y=f0[2].y, mode="markers", marker=dict(color=RED, size=12, symbol="diamond"), name="Policy rate")], frames=frames)
    fig.update_layout(updatemenus=[dict(type="buttons", x=0, y=-0.12, buttons=[dict(label="Play", method="animate", args=[None, {"frame": {"duration": 80, "redraw": False}, "fromcurrent": True}]),
                                                                       dict(label="Pause", method="animate", args=[[None], {"mode": "immediate"}])])],
                      sliders=[dict(steps=[dict(method="animate", label=l[:4] if l.endswith("01") else "", args=[[l], {"mode": "immediate", "frame": {"duration": 0}}]) for l in labels],
                                    x=0.1, len=0.9, y=-0.08)])
    style(fig, "TES curve, January 2003", "Nelson-Siegel zero-coupon curves; press Play", h=620)
    fig.update_xaxes(title="Maturity (years)", range=[0, 15])
    fig.update_yaxes(title="%", range=[-1, 18])
    save(fig, "curve_animation", png=False)


def make(m, d, monthly, pol, infl):
    factors_chart(d, pol)
    surface(monthly)
    breakeven_chart(monthly)
    short_end_chart(monthly, m["tests"]["short_end"]["regression"])
    today_chart(m)
    animated(monthly)
