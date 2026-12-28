#!/usr/bin/env python3
"""Haftalık sektör sırası (ısı tablosundaki "sıra değişimi"): docs/(bist/)data/sektor_sira.json, son 26 hafta.

Her hafta sonu sektor_log.py ekler. `geriye` modu eksik geçmiş haftaları bugünkü formülle (market.rel) ESKİ KAPANIŞLARDAN hesaplar:
  python scripts/sektor_sira.py --pazar abd|bist --market market.json [--hafta 9]
Geriye dönük haftalar bugünkü grup üyeleriyle hesaplanır ve `geriye` listesinde işaretlidir; canlı kaydın üstüne yazmaz.
"""
import argparse
import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]
YOL = {"abd": ROOT / "docs/data/sektor_sira.json", "bist": ROOT / "docs/bist/data/sektor_sira.json"}
SAKLA = 26


def sirala(G):
    """[{sym, kind, rs}] → {sym: [türü içindeki sıra, rs]}"""
    out, say = {}, {}
    for x in sorted((g for g in G if g["rs"] is not None), key=lambda g: -g["rs"]):
        say[x["kind"]] = say.get(x["kind"], 0) + 1
        out[x["sym"]] = [say[x["kind"]], round(x["rs"], 2)]
    return out


def marketten(m):
    return sirala([dict(sym=g["sym"], kind=g.get("kind", "sektör"), rs=(g.get("rs") or {}).get("score")) for g in m.get("groups") or [] if not g.get("stale")])


def oku(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"geriye": [], "haftalar": {}}


def ekle(pazar, gun, S, geriye=False, yol=None):
    p = Path(yol or YOL[pazar])
    d = oku(p)
    if geriye and gun in d["haftalar"] and gun not in d["geriye"]:
        return
    d["haftalar"][gun] = S
    d["geriye"] = sorted(set(d["geriye"]) | {gun}) if geriye else [x for x in d["geriye"] if x != gun]
    d["haftalar"] = dict(sorted(d["haftalar"].items())[-SAKLA:])
    d["geriye"] = [x for x in d["geriye"] if x in d["haftalar"]]
    p.write_text('{"geriye": ' + json.dumps(d["geriye"]) + ',\n "haftalar": {\n' + ",\n".join(json.dumps(k) + ":" + json.dumps(v, separators=(",", ":")) for k, v in d["haftalar"].items()) + "\n}}\n", encoding="utf-8")


def ay_geri(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 - n, 12)
    for g in range(d.day, 0, -1):
        try:
            return date(y, m + 1, g)
        except ValueError:
            continue


def perf(K, gun):
    """K: [(tarih, kapanış)] sıralı → {w, m1, m3, m6} yüzde; veri yetmiyorsa None."""
    def son(d):
        o = None
        for t, c in K:
            if t > d:
                break
            o = c
        return o
    b = son(gun)
    if b is None or max(t for t, _ in K if t <= gun) < gun - timedelta(days=7):
        return dict(w=None, m1=None, m3=None, m6=None)
    return {k: None if not (a := son(d)) else (b / a - 1) * 100 for k, d in (("w", gun - timedelta(days=7)), ("m1", ay_geri(gun, 1)), ("m3", ay_geri(gun, 3)), ("m6", ay_geri(gun, 6)))}


def hesapla(gun, endeks, gruplar):
    """gruplar: [{sym, kind, uyeler: [K, ...]}]; tek üyeli (fon) grup kendi getirisi, çok üyeli grup üye ortancası."""
    import market as mk
    e, L = perf(endeks, gun), []
    for g in gruplar:
        P = [perf(K, gun) for K in g["uyeler"] if K]
        gp = {k: (lambda v: statistics.median(v) if v else None)([p[k] for p in P if p[k] is not None]) for k in ("w", "m1", "m3", "m6")}
        L.append(dict(sym=g["sym"], kind=g["kind"], rs=mk.rel(gp, e)["score"]))
    return sirala(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pazar", choices=["abd", "bist"], required=True); ap.add_argument("--market", required=True); ap.add_argument("--hafta", type=int, default=9)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / "teknik"))
    import veri_cek as V
    m = json.loads(Path(a.market).read_text(encoding="utf-8")); IST = timezone(timedelta(hours=3))

    def cek(s):
        for _ in range(3):
            try:
                return s, sorted((datetime.fromtimestamp(b["t"], IST).date(), b["c"]) for b in V.cek(s, "1D", 330))
            except Exception as ex:  # noqa: BLE001
                h = ex
        print(f"  {s}: {str(h)[:80]}")
        return s, None
    if a.pazar == "abd":
        bench, G = "AMEX:SPY", [dict(sym=g["sym"], kind=g["kind"], uye=[f"{g['exch']}:{g['sym']}"]) for g in m["groups"]]
    else:
        import common, market_bist as mb, tvscan  # noqa: E401
        uni = common.load_json(mb.UNIVERSE); U = {}
        for x in tvscan.screen([{"left": "market_cap_basic", "operation": "greater", "right": uni["picks"]["min_mcap"]}], cols=mb.COLS, market="turkey", types=["stock"]) or []:
            if g := mb.group_of(uni, x):
                U.setdefault(g, []).append("BIST:" + x["name"])
        bench, G = "BIST:XU100", [dict(sym=g["sym"], kind=g["kind"], uye=U.get(g["sym"], [])) for g in uni["groups"]]
    with ThreadPoolExecutor(6) as ex:
        D = dict(ex.map(cek, [bench] + sorted({u for g in G for u in g["uye"]})))
    for g in G:
        g["uyeler"] = [D.get(u) for u in g["uye"]]
    gunler = [t for t, _ in D[bench]]
    son = [t for t, n in zip(gunler, gunler[1:]) if t.isocalendar()[:2] != n.isocalendar()[:2]]
    if gunler[-1].weekday() == 4 or gunler[-1].isocalendar()[:2] != datetime.now(IST).date().isocalendar()[:2]: son.append(gunler[-1])   # tatille kısalan hafta da kapanmıştır
    for t in son[-a.hafta:]:
        S = hesapla(t, D[bench], G); d = oku(YOL[a.pazar]); k = str(t)
        canli = d["haftalar"].get(k) if k not in d["geriye"] else None
        if canli:                                                      # doğrulama: canlı kayıtla geriye hesap ne kadar tutuyor
            o = [s for s in canli if s in S]; f = [abs(canli[s][1] - S[s][1]) for s in o]
            print(f"DOĞRULAMA {k}: {len(o)} grup, rs farkı ortanca {statistics.median(f):.2f} en çok {max(f):.2f}, sıra farkı en çok {max(abs(canli[s][0] - S[s][0]) for s in o)}")
        ekle(a.pazar, k, S, geriye=True)
        print(k, dict(list(S.items())[:5]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
