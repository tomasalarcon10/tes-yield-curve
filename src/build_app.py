"""Inlines app/engine.js and the monthly data into one page: outputs/tes_curve.html."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(app, metrics):
    payload = {"data": app, "now": metrics["now"], "tests": metrics["tests"]}
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "engine.js").read_text(encoding="utf-8")
    html = html.replace("/*ENGINE_JS*/", js).replace("/*DATA*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"))
    (ROOT / "outputs" / "tes_curve.html").write_text(html, encoding="utf-8")
