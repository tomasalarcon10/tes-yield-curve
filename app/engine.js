// Twin of src/curve.py. tests/parity_test.js checks they agree.
(function () {
  "use strict";
  const MATS = [1.0, 5.0, 10.0];
  function loadings(t, lam) { const x = lam * t; if (x === 0) return [1.0, 1.0, 0.0]; const l1 = (1 - Math.exp(-x)) / x; return [1.0, l1, l1 - Math.exp(-x)]; }
  const cc = y => Math.log(1 + y / 100);
  const ea = r => (Math.exp(r) - 1) * 100;
  function solve3(A, b) {
    const M = A.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < 3; c++) {
      let p = c;
      for (let r = c; r < 3; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < 3; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k < 4; k++) M[r][k] -= f * M[c][k]; }
    }
    const x = [0.0, 0.0, 0.0];
    for (const r of [2, 1, 0]) { let s = M[r][3]; for (let k = r + 1; k < 3; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; }
    return x;
  }
  const factors = (y1, y5, y10, lam) => solve3(MATS.map(t => loadings(t, lam)), [cc(y1), cc(y5), cc(y10)]);
  function yieldAt(f, t, lam) { const [a, b, c] = loadings(t, lam); return f[0] * a + f[1] * b + f[2] * c; }
  const forward = (f, t1, t2, lam) => (yieldAt(f, t2, lam) * t2 - yieldAt(f, t1, lam) * t1) / (t2 - t1);
  const breakeven = (n, r) => ((1 + n / 100) / (1 + r / 100) - 1) * 100;
  window.Curve = { loadings, factors, yieldAt, forward, breakeven, ea };
})();
