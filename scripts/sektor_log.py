#!/usr/bin/env python3
"""Haftalık sektör sinyali kaydı: haftanın son kapanışında grup sıraları ve etiketleri `sektor_log.json`a bir satır eklenir.

Amaç: "Lider / Ol" dediklerimizin sonraki haftalarda gerçekten kazandırıp kazandırmadığını ölçmek. Geçmiş satır değiştirilmez.
Kullanım: python scripts/sektor_log.py --pazar abd --market market.json [--kontrol]   (kontrol: gerekiyorsa çıkış 0, değilse 1)
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sektor_sira  # noqa: E402
import takvim  # noqa: E402

YOL = {"abd": "docs/data/sektor_log.json", "bist": "docs/bist/data/sektor_log.json"}
ALAN = ["sira", "rs", "rs_1a", "rs_3a", "rs_6a", "trend", "ceyrek", "karar", "kapanis", "hafta_getiri"]


def hafta(pazar, market, now):
    """market.json bir haftanın son kapanışını taşıyorsa o gün (YYYY-AA-GG), değilse None."""
    t = datetime.fromisoformat(market["updated"]).astimezone(takvim.TZ[pazar])
    son = takvim.son_tamamlanan(pazar, t)
    if not takvim.hafta_sonu_mu(son, pazar):
        return None
    sonraki_seans = t.date() != son and takvim.islem_gunu(t.date(), pazar) and (t.hour, t.minute) >= (9, 30)
    return None if sonraki_seans else son.isoformat()


def satir(gun, m):
    r = m.get("regime") or {}
    g = {}
    for x in m.get("groups") or []:
        if x.get("stale"):
            continue
        rs = x.get("rs") or {}
        g[x["sym"]] = [x.get("rank"), rs.get("score"), rs.get("m1"), rs.get("m3"), rs.get("m6"), (x.get("trend") or {}).get("points"),
                       x.get("quadrant"), x.get("verdict"), x.get("close"), (x.get("perf") or {}).get("w")]
    lider = [k for k, v in g.items() if str(v[7]).startswith(("Ol", "Erken"))]
    bench = next(iter(m.get("benchmarks") or {"": {}}))
    return {"hafta": gun, "rejim": (r.get("kural") or {}).get("kod"), "bot_puani": f"{r.get('score')}/{r.get('max')}",
            "endeks": [bench, ((m.get("benchmarks") or {}).get(bench) or {}).get("close")], "gruplar": g,
            "adaylar": {k: [[p["t"], p["close"], p["rs"]] for p in (m.get("picks") or {}).get(k) or []] for k in lider},
            "tarama": [[p["t"], p["close"], p["rs"], p["engel"]] for p in (m.get("tarama") or {}).get("liste") or []]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pazar", choices=["abd", "bist"], required=True)
    ap.add_argument("--market", required=True)
    ap.add_argument("--kontrol", action="store_true")
    a = ap.parse_args(argv)
    with open(a.market, encoding="utf-8") as f:
        m = json.load(f)
    yol = YOL[a.pazar]
    log = {"alanlar": ALAN, "haftalar": []}
    if os.path.exists(yol):
        with open(yol, encoding="utf-8") as f:
            log = json.load(f)
    gun = hafta(a.pazar, m, datetime.now(timezone.utc))
    if not gun or any(x["hafta"] == gun for x in log["haftalar"]):
        print("sektör kaydı: gerek yok")
        return 1
    if a.kontrol:
        return 0
    log["haftalar"].append(satir(gun, m))
    with open(yol, "w", encoding="utf-8") as f:
        f.write('{"alanlar": ' + json.dumps(log["alanlar"], ensure_ascii=False) + ',\n "haftalar": [\n'
                + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in log["haftalar"]) + "\n]}\n")
    sektor_sira.ekle(a.pazar, gun, sektor_sira.marketten(m))
    print(f"sektör kaydı: {gun} ({len(log['haftalar'])} hafta)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
