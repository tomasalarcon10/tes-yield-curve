# Colombia's TES Yield Curve: 2003-2026

How has Colombia's government bond curve moved, and what does it anticipate? This project rebuilds the TES curve every day from 2003 to 2026 with a **Nelson-Siegel** model, for nominal (peso) and inflation-linked (UVR) bonds. It animates the curve's history and tests what it got right about future interest rates and inflation.

All numbers come from `outputs/metrics.json`, which `src/report.py` writes.

**Animation (LinkedIn):** [outputs/tes_curve_animation.mp4](outputs/tes_curve_animation.mp4). It is 54 seconds long: the peso and UVR curves month by month, with the policy rate and inflation alongside, pausing on seven moments. An interactive version is in `outputs/charts/curve_animation.html`.

![Today](outputs/charts/curve_today.png)

## What the curve says today (2026-12-04)

- **Rates.** The 1-year TES yields **12.46%** against a policy rate of 12.25%. A gap of 0.21 points means the market prices **no cuts over the next year**.
- **Shape.** The curve is almost flat: 10-year minus 1-year is 0.65 points, against 2.55 on average since 2003. Year-by-year forwards put the 1-year rate at 12.6% in 1y, 13.1% in 3y, 13.3% in 5y.
- **Inflation.** Breakeven inflation (nominal vs UVR TES) is **7.2%** over the next year, 5.7% over five years and 5.9% for the five years after that. Inflation is 6.62% (2026-11) against a 3% target.
- **Reading.** The market expects inflation to come down but stay well above target for a decade. Breakevens also contain an inflation risk premium, so the expectation itself is somewhat lower.

## How well has the curve anticipated? (monthly, 2003-2025)

| What the curve implied | Outcome a year later | Result |
|---|---|---|
| 1-year TES minus policy rate | Policy rate change over the next 12 months | **Yes.** Slope 0.98 (t = 2.8; not different from 1), R² 0.25. Right direction 68% of the time when the gap exceeded half a point |
| 1-year breakeven inflation | CPI inflation 12 months later | **Better than the alternatives.** Error 2.58 points, against 2.77 for "inflation stays where it is" and 3.32 for "inflation returns to 3%". On average it ran 0.9 points below what happened |
| 1-year forward rate one year ahead | The 1-year rate a year later | **No.** Error 2.80 points, against 2.38 for "no change". Forwards sat 1.0 points above the outcome on average. The Fama-Bliss slope is 0.15, far from 1 (t = -3.4) |
| Slope (10y minus 1y) | Policy rate change over the next 12 months | **Weak.** Slope 0.43 (t = 1.8). In the 2 months that ended inverted, the policy rate was cut over the next year, by 2.5 points on average |

These results fit together:

- **The short end anticipates the central bank.** It is pricing the next few policy meetings.
- **Breakevens anticipate inflation better than the obvious rules of thumb.**
- **Long forwards contain a term premium.** They overstate future rates and are no use as point forecasts, which is consistent with the TES market demanding to be paid for duration risk.

Errors use overlapping 12-month windows, so the t-statistics are Newey-West with 12 lags.

![Short end](outputs/charts/short_end_vs_policy.png)

![Breakevens](outputs/charts/breakeven_vs_inflation.png)

## How the curve has moved

The Nelson-Siegel factors summarize each day's curve in three numbers: level (the long-run rate), slope and curvature.

- **The level** averaged 9.9% (continuously compounded), from 5.5% to 16.9%.
- **The curve sloped upward almost all the time.** It was inverted (10-year below 1-year) on 1.5% of days, in 2023 (22 days, with the policy rate at its 13.25% peak) and especially in 2026 (59 days), a year in which the policy rate rose from 9.25% to 12.25%: short yields rose with it faster than long ones.
- **The extremes.**
  - The steepest curve, and the highest 10-year yield at 17.15%, came in April 2003.
  - The lowest 1-year yield was 1.78% in 2021-02, with the policy rate at 1.75%.
  - The deepest inversion came in 2023-07: 1-year 10.45%, 10-year 10.05%, policy rate 13.25%.
- **Ten-year breakeven inflation** ranged from 2.6% to 8.8% (average 4.7%).

![Factors](outputs/charts/factors.png)

![Surface](outputs/charts/curve_surface_3d.png)

## Method

- **Data.** Banco de la República's daily zero-coupon TES yields at 1, 5 and 10 years, for pesos and UVR, 2003-01-02 to 2026-12-04. Also its policy rate (daily) and annual CPI inflation and target (monthly). Everything was downloaded from the bank's statistics service (SUAMECA) and saved in `data/`.
- **Cleaning.** A value more than 1 point away from the median of its own series over the surrounding 21 days is treated as an isolated error and dropped (178 of about 33,000 points; most in the short UVR yield, which trades little). An example is a 1-year peso yield of 0.51% on 23 June 2009, with the policy rate at 4.5%.
- **Nelson-Siegel.** The bank estimates its curve with Nelson-Siegel (1987) and publishes three points. With the decay parameter fixed (Diebold and Li's λ = 0.7308 per year, which puts the hump at 2.5 years), three points determine the level, slope and curvature exactly. So each day's full curve, its forwards and its breakevens are rebuilt from the published points. Yields are converted from effective annual to continuous compounding for the fit and back for display.
- **What this is not.** Because three points identify three factors exactly, the fit errors are zero by construction and are not a test of the model. The tests are the forecasting exercises above.
- **Breakeven inflation.** Computed as (1 + nominal) / (1 + real) - 1 at the same maturity. It is a market price, not a survey of expectations: it includes inflation and liquidity premiums.

## The app

`outputs/tes_curve.html` has a month slider and a Play button. For each month it shows the peso and UVR curves, the implied path of 1-year rates, the breakeven curve against that month's inflation, and the key numbers. A panel states today's reading and the track record.

The page runs `app/engine.js`, a port of `src/curve.py`. `tests/parity_test.js` checks it against Python for all 288 months (factors, curves at nine maturities, ten forwards and three breakevens per month), then drives the page in Chromium.

## Run it

```
pip install -r requirements.txt
python src/fetch.py      # optional: download the series again from Banco de la República
python src/report.py     # curves, tests, app and charts
python src/anim.py       # the MP4 animation (about 1 minute, needs ffmpeg)
pytest -q tests
node tests/parity_test.js    # needs: npm install playwright
```

## Files

- `src/data.py` reads and cleans the series.
- `src/curve.py` holds Nelson-Siegel, forwards and breakevens.
- `src/analysis.py` builds the daily factors and runs the forecasting tests.
- `src/report.py` writes the metrics and outputs.
- `src/charts.py` makes the charts and the interactive animation.
- `src/anim.py` renders the MP4.
- `app/engine.js`, `app/index.html`, `src/build_app.py`, `src/parity.py` make the app and its parity cases.

## Development process and use of AI

I built this with Claude (Anthropic) as a pair programmer. I chose the question and the tests; Claude helped find Banco de la República's data service, write the curve code, the JavaScript port, the animation and the tests. The data-cleaning rule was set after looking at obvious errors (a 0.51% 1-year rate in 2009). Its effect is reported (points dropped per series) and kept mechanical. The Nelson-Siegel fit is described as exactly identified, rather than presented as a good fit.

## Sources

- Banco de la República, Tasas cero cupón TES (pesos and UVR, 1, 5 and 10 years), tasa de política monetaria, inflación total anual y meta: https://suameca.banrep.gov.co/estadisticas-economicas/
- Nelson, C. and Siegel, A. (1987). Parsimonious modeling of yield curves. Journal of Business 60(4).
- Diebold, F. and Li, C. (2006). Forecasting the term structure of government bond yields. Journal of Econometrics 130(2).
- Fama, E. and Bliss, R. (1987). The information in long-maturity forward rates. American Economic Review 77(4).
- Newey, W. and West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. Econometrica 55(3).
