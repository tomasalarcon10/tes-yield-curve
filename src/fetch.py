"""Download the Banco de la República series again (run on your own computer).

    python src/fetch.py

Uses the public JSON service behind the SUAMECA statistics portal (the same one the portal's charts read). Writes:
    data/banrep_tes_zero_coupon.json.gz   menu 220002: zero-coupon TES yields, pesos and UVR, 1, 5 and 10 years, daily since 2003
    data/banrep_inflation.json.gz         menu 100001: annual CPI inflation and the inflation target, monthly
    data/banrep_policy_rate.json.gz       menu 59: monetary policy rate, daily
If your system lacks the intermediate certificate of BanRep's server, set SSL_CERT_FILE to a bundle that includes it.
"""
from __future__ import annotations

import gzip
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService/consultaMenuXId?idMenu={}"
MENUS = {220002: "banrep_tes_zero_coupon.json.gz", 100001: "banrep_inflation.json.gz", 59: "banrep_policy_rate.json.gz"}

if __name__ == "__main__":
    for menu, name in MENUS.items():
        req = urllib.request.Request(URL.format(menu), headers={"User-Agent": "Mozilla/5.0 (research script)",
                                                                "Referer": "https://suameca.banrep.gov.co/estadisticas-economicas/"})
        with urllib.request.urlopen(req, timeout=120) as r:
            x = json.loads(r.read())
        with gzip.open(ROOT / "data" / name, "wt") as f:
            json.dump(x, f)
        print(name, [(s["id"], len(s["data"])) for s in x["SERIES"]])
