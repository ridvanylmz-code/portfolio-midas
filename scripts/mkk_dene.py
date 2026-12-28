#!/usr/bin/env python3
"""MKK "KAP Veri Yayın Servisi" bağlantı denemesi (elle çalışır). Anahtarı asla yazdırmaz; yalnız durum kodu ve herkese açık bildirim başlıkları.
Kimlik: HTTP Basic, kullanıcı = API Key, parola = API Secret. MKK_API_KEY tek başına "anahtar:gizli" biçiminde de olabilir. Sınır dakikada 6 istek."""
import json
import os
import sys
import time

import requests

KOK = "https://apigwdev.mkk.com.tr/api/vyk"


def iste(yol, kimlik, **p):
    try:
        r = requests.get(KOK + yol, params=p, auth=kimlik, timeout=40)
    except requests.RequestException as ex:
        print(f"{yol} {p}: bağlantı hatası {type(ex).__name__}")
        return None
    print(f"{yol} {p}: HTTP {r.status_code} · {len(r.content)} bayt · {r.text[:300]!r}")
    time.sleep(12)
    try:
        return r.json() if r.ok else None
    except ValueError:
        return None


def main():
    k, s = os.environ.get("MKK_API_KEY", "").strip(), os.environ.get("MKK_API_SECRET", "").strip()
    print(f"MKK_API_KEY: {'var' if k else 'YOK'}, {len(k)} karakter, iki nokta {'var' if ':' in k else 'yok'} · MKK_API_SECRET: {'var' if s else 'YOK'}, {len(s)} karakter")
    if not k:
        return 1
    if not s and ":" in k:
        k, s = (x.strip() for x in k.split(":", 1))
    d = iste("/lastDisclosureIndex", (k, s))
    if d is None:
        return 1
    son = int(d.get("lastDisclosureIndex") if isinstance(d, dict) else d)
    L = iste("/disclosures", (k, s), disclosureIndex=son - 40)
    print("bildirim sayısı", len(L or []))
    for x in (L or [])[:3] + (L or [])[-3:]:
        print(json.dumps(x, ensure_ascii=False)[:300])
    for n in (son, son - 40):                            # veri güncel mi: bildirimin tarihi
        x = iste(f"/disclosureDetail/{n}", (k, s), fileType="data") or {}
        print("TARİH", n, {a: b for a, b in x.items() if any(z in a.lower() for z in ("time", "date", "year", "period")) and not isinstance(b, (list, dict))})
    iste("/disclosures", (k, s), disclosureIndex=son + 1)   # sonrası var mı
    iste("/members", (k, s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
