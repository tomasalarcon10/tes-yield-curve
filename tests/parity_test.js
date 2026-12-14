// app/engine.js against src/curve.py for every month (outputs/parity_cases.json), then the page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
global.window = {};
eval(fs.readFileSync(path.join(root, "app/engine.js"), "utf8"));
const C = window.Curve;
const P = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity_cases.json"), "utf8"));
const D = JSON.parse(fs.readFileSync(path.join(root, "outputs/curves.json"), "utf8"));
let n = 0, bad = 0, worst = 0;
const near = (a, b, w) => { n++; const d = Math.abs(a - b); if (d > worst) worst = d; if (!(d <= 1e-10)) { bad++; if (bad < 6) console.log("mismatch", w, a, b); } };
P.cases.forEach((c, k) => {
  for (const cur of ["cop", "uvr"]) {
    if (!c[cur]) continue;
    const f = C.factors(D[cur + "_1y"][k], D[cur + "_5y"][k], D[cur + "_10y"][k], D.lambda);
    f.forEach((x, i) => near(x, c[cur].factors[i], "factor"));
    P.grid.forEach((t, i) => near(C.ea(C.yieldAt(f, t, D.lambda)), c[cur].curve[i], "curve"));
    for (let t = 0; t < 10; t++) near(C.ea(C.forward(f, t, t + 1, D.lambda)), c[cur].fwd[t], "fwd");
  }
  if (c.be) ["1y", "5y", "10y"].forEach((m, i) => near(C.breakeven(D["cop_" + m][k], D["uvr_" + m][k]), c.be[i], "be"));
});
console.log(`engine parity: ${P.cases.length} months, ${n} values, worst gap ${worst.toExponential(2)}, ${bad} mismatches`);
(async () => {
  const { chromium } = require("playwright");
  const b = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await b.newPage({ viewport: { width: 1500, height: 1000 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/tes_curve.html"));
  await p.waitForTimeout(1000);
  await p.$eval("#m", el => { el.value = 100; el.dispatchEvent(new Event("input")); });
  await p.waitForTimeout(200);
  const shown = await p.$eval("#kpis .kpi .v", e => e.textContent);
  const want = D.cop_1y[100].toFixed(2) + "%";
  console.log(`browser: month ${D.months[100]} shows 1-year ${shown}, data ${want}; ${errs.length} page errors`);
  await b.close();
  const ok = bad === 0 && shown === want && errs.length === 0;
  console.log(ok ? "PASS" : "FAIL"); process.exit(ok ? 0 : 1);
})();
