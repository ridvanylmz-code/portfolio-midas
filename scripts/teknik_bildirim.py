#!/usr/bin/env python3
"""Haftalık teknik analiz emir planı için Telegram bildirimi (docs/teknik/data).

Kullanım: python scripts/teknik_bildirim.py us|bist [--dry]
- Plan: docs/teknik/data/salinim.json (Claude haftalık analizden sonra yazar; adet içermez).
- ATR ve plan tarihi: docs/teknik/data/meta.json.
- Fiyat: izleme iş akışının yeni yazdığı quotes.json (us: docs/data, bist: docs/bist/data).
- Durum: docs/teknik/data/bildirim_durum_<pazar>.json (aynı bildirim tekrar gitmesin).

Bildirimler (common.send_telegram; iş akışında giden kutusuna yazılır, push sonrası gönderilir):
  ✅ geçti     : fiyat seviyeyi geçti (satış/sigorta yukarı, alış/stop/uyarı aşağı); emir başına günde YALNIZ ilk geçiş
  🔔 yaklaştı  : ayrı mesaj gitmez; 0,5 ATR'den yakın emirler portföy raporuna eklenir (rapor_satirlari).
                 Rapor, bugün geçilmiş ve hâlâ geçili stop/uyarıları da yazar (gün içi ikinci kırılma kaçmasın).
  Kapanış koşullu emirlerde (sigorta, çekirdek stop) mesaj "karar günlük kapanışta" der.
Plan 14 günden eskiyse bildirim gönderilmez; günde bir kez "plan eski" notu gider.
"""
import argparse
import json
import os
import sys
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

D = common.ROOT / "docs" / "teknik" / "data"
QUOTES = {"us": common.ROOT / "docs" / "data" / "quotes.json", "bist": common.ROOT / "docs" / "bist" / "data" / "quotes.json"}
CUR = {"us": "$", "bist": "₺"}
YUKARI = {"sat", "sigorta"}           # fiyat yukarı geçince tetiklenir
KAPANIS = {"sigorta", "stop"}
AD = {"sat": "Sat", "al": "Geri al", "sigorta": "Sigorta", "stop": "Çekirdek stop", "yedek": "Kenardaki", "uyari": "Uyarı"}
ESKI_GUN = 14
YAKIN_ATR = 0.5
TZ = {"us": ZoneInfo("America/New_York"), "bist": ZoneInfo("Europe/Istanbul")}   # "günde bir" piyasanın gününe göre


def oku(p, varsayilan):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return varsayilan


def fiyat_al(q):
    if not q:
        return None
    ext = q.get("ext")
    ext = ext if isinstance(ext, dict) else {}   # raporda ext="pre"|"post": "c" zaten kapanış sonrası/ön piyasa fiyatı
    p = ext.get("p") if ext.get("sess") in ("pre", "post") else None
    p = p or q.get("c")
    try:
        p = float(p)
    except (TypeError, ValueError):
        return None
    return p if p > 0 else None


def f2(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def hedef(tip):
    return "ust" if tip in YUKARI else "alt"


def metin(h, p, r, pazar, son):
    t = r["tip"]
    ek = " · karar günlük kapanışta" if t in KAPANIS else ""
    return f"<b>{h}</b> {CUR[pazar]}{f2(p)} · {'Al' if r.get('emir', '').startswith('1 porsiyon al') else AD.get(t, t)} — {common.e(r.get('emir', ''))} {f2(float(r['fiyat']))} {son}{ek}"


def grafik_adi(r):
    """Stop grafiğindeki çizginin adı; stop olmayan satırda (satış, alış, B hedefi) None."""
    em = r.get("emir", "")
    if r.get("tip") == "stop":
        return "Çekirdek stop" if "çekirdek" in em else "Stop"
    if r.get("tip") == "uyari" and em.startswith("Merdiven"):
        return em.split(":")[0].replace("Merdiven ", "").capitalize() + " stop"
    return None


def rapor_satirlari(pazar, quotes, now=None):
    """Portföy raporuna eklenecek satırlar: bugün geçilmiş ve hâlâ geçili stop/uyarılar + yaklaşılan emirler."""
    bugun = (now or datetime.now(timezone.utc)).astimezone(TZ[pazar]).date()
    meta = oku(D / "meta.json", {}).get("hisseler", {})
    durum = oku(D / f"bildirim_durum_{pazar}.json", {})
    gecti, yakin = [], []
    for r in oku(D / "salinim.json", []):
        h, t = r.get("hisse"), r.get("tip")
        m = meta.get(h) or {}
        if m.get("pazar") != pazar or r.get("fiyat") is None or t in (None, "not"):
            continue
        p, atr = fiyat_al(quotes.get(h)), float(m.get("atr") or 0)
        if p is None or atr <= 0 or (bugun - date.fromisoformat(m.get("plan", bugun.isoformat()))).days > ESKI_GUN:
            continue
        f = float(r["fiyat"])
        if ("ust" if p >= f else "alt") == hedef(t):
            if t in ("stop", "uyari") and (durum.get(r.get("id")) or {}).get("gecti") == bugun.isoformat():
                gecti.append("✅ " + metin(h, p, r, pazar, "bugün geçildi, hâlâ geçili"))
        elif abs(p - f) / atr <= YAKIN_ATR:
            yakin.append("🔔 " + metin(h, p, r, pazar, f"seviyesine {str(round(abs(p - f) / atr, 1)).replace('.', ',')} ATR"))
    return gecti + yakin


def bekleyen_sat(pazar, eldeki, now=None):
    """Haftalık stop özeti için: eldeki hisselerde plandaki 'SAT — …' (4 saat / haftalık merdiven) satırları."""
    bugun = (now or datetime.now(timezone.utc)).astimezone(TZ[pazar]).date()
    meta, out = oku(D / "meta.json", {}).get("hisseler", {}), []
    for r in oku(D / "salinim.json", []):
        h, m = r.get("hisse"), meta.get(r.get("hisse")) or {}
        if m.get("pazar") != pazar or h not in eldeki or not str(r.get("emir", "")).startswith("SAT"):
            continue
        plan = date.fromisoformat(m.get("plan", bugun.isoformat()))
        if (bugun - plan).days <= ESKI_GUN:
            out.append(f"⛔ <b>{h}</b>: {common.e(r['emir'])} · çizgi {r.get('fiyat_metin', '')} · plan {plan:%d.%m}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pazar", choices=["us", "bist"])
    ap.add_argument("--dry", action="store_true", help="göndermeden yazdır, durumu kaydetme")
    a = ap.parse_args(argv)
    plan = oku(D / "salinim.json", [])
    meta = oku(D / "meta.json", {}).get("hisseler", {})
    quotes = oku(QUOTES[a.pazar], {}).get("quotes", {})
    durum = oku(D / f"bildirim_durum_{a.pazar}.json", {})
    once = json.dumps(durum, sort_keys=True)
    gun = datetime.now(TZ[a.pazar]).date()
    bugun = gun.isoformat()
    satir, eski, sesli, grafik = [], [], False, []
    for h, m in sorted(meta.items()):
        if m.get("pazar") != a.pazar:
            continue
        p = fiyat_al(quotes.get(h))
        atr = float(m.get("atr") or 0)
        if p is None or atr <= 0:
            continue
        yas = (gun - date.fromisoformat(m.get("plan", bugun))).days
        if yas > ESKI_GUN:
            eski.append(f"{h} ({yas} gün)")
            continue
        fy = [float(r["fiyat"]) for r in plan if r.get("hisse") == h and r.get("fiyat") is not None]
        if fy and (p > max(fy) or p < min(fy)) and durum.get(f"_harita_{h}") != bugun:
            durum[f"_harita_{h}"] = bugun
            satir.append(f"⚠️ <b>{h}</b> {CUR[a.pazar]}{f2(p)} emir haritasının dışında ({f2(min(fy))}–{f2(max(fy))}) — ara güncelleme gerekli")
        for r in plan:
            if r.get("hisse") != h or r.get("fiyat") is None or r.get("tip") in (None, "not"):
                continue
            f, t, rid = float(r["fiyat"]), r["tip"], r["id"]
            st = durum.setdefault(rid, {})
            if st.get("hafta") != r.get("hafta"):          # yeni plan: durumu sıfırla, ilk görüşte gönderme
                st.clear(); st["hafta"] = r.get("hafta"); st["taraf"] = "ust" if p >= f else "alt"
                continue
            taraf = "ust" if p >= f else "alt"
            if taraf != st.get("taraf"):
                st["taraf"] = taraf
                if taraf == hedef(t) and st.get("gecti") != bugun:
                    satir.append("✅ " + metin(h, p, r, a.pazar, "geçildi"))
                    st["gecti"] = bugun
                    ad = grafik_adi(r)
                    if ad:
                        grafik.append({"t": h, "ad": ad, "seviye": f})
                    sesli = True
    if eski and durum.get("_eski") != bugun:
        durum["_eski"] = bugun
        satir.append("⏳ Plan eski, bildirim durdu: " + ", ".join(eski) + " — haftalık analiz gerekli")
    if satir:
        url = os.environ.get("TEKNIK_URL", "")
        msg = "📐 <b>Teknik plan</b>\n" + "\n".join(satir) + (f"\n<a href=\"{url}\">Pano</a>" if url else "")
        if a.dry:
            print(msg)
        else:
            common.send_telegram(msg, konu="stop", sessiz=not sesli, grafik=grafik)
    if not a.dry and json.dumps(durum, sort_keys=True) != once:   # yalnız durum değişince yaz (boş commit olmasın)
        durum["_son"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(D / f"bildirim_durum_{a.pazar}.json", "w", encoding="utf-8") as f:
            json.dump(durum, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"teknik_bildirim {a.pazar}: {len(satir)} satır")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as ex:  # izleme iş akışını asla düşürmesin
        print(f"[WARN] teknik_bildirim: {type(ex).__name__}: {ex}")
        sys.exit(0)
