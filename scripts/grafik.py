#!/usr/bin/env python3
"""Stop uyarısına mum grafiği (DENEME; Rıdvan, 27.12.2026). Yalnız herkese açık fiyat verisi çizilir: adet, maliyet, nakit yok.

Aç / kapat: monitor.yml ve monitor-bist.yml içindeki STOP_GRAFIK ("1" açık, "0" kapalı). Kapalıyken uyarılar eskisi gibi yalnız metindir.
Akış: uyarıyı üreten betik mesaja `grafik` listesi ekler ({"t", "ad", "seviye"}); flush_outbox.py ÖNCE metni gönderir,
sonra grafiği çizip ayrı ve sessiz fotoğraf olarak yollar. Grafikteki hiçbir hata metin uyarısını geciktirmez ya da düşürmez.

Kullanım: python scripts/grafik.py RKLB --seviye 52.4 --out /tmp/rklb.png     (yalnız dosya)
          python scripts/grafik.py RKLB --gonder                             (Telegram'a "DENEME" etiketiyle)
"""
import argparse
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

BAR = 70          # grafikte gösterilen işlem günü
EN_COK = 3        # bir mesaj için en fazla grafik
ZEMIN, YAZI, SOLUK, IZGARA = "#0f1420", "#e8ecf4", "#8b95a8", "#222a3a"
YUKARI, ASAGI, STOP, ORT = "#2ebd85", "#f6465d", "#ffb020", "#5aa9ff"


def acik():
    return os.environ.get("STOP_GRAFIK", "0").strip() == "1"


def f2(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def barlar(t, pazar=None):
    """Yahoo günlük mumları → [(tarih, a, y, d, k, hacim)]; eksik satırlar atlanır."""
    import requests
    from datetime import datetime, timezone
    s = t.replace(".", "-") + (".IS" if (pazar or common.MARKET) == "bist" else "")
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", params={"range": "1y", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    r.raise_for_status()
    d = r.json()["chart"]["result"][0]
    q, gmt = d["indicators"]["quote"][0], d["meta"].get("gmtoffset") or 0
    out = []
    for ts, *x in zip(d["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]):
        if None not in x[:4]:
            out.append((datetime.fromtimestamp(ts + gmt, timezone.utc).strftime("%Y-%m-%d"), *map(float, x[:4]), float(x[4] or 0)))
    return out


def ciz(t, seviyeler, bar, yol, cur=None):
    """seviyeler: [(ad, fiyat)]. PNG'yi `yol`a yazar."""
    import matplotlib
    matplotlib.use("Agg")
    import mplfinance as mpf
    import pandas as pd
    cur = cur or common.CUR
    d = pd.DataFrame(bar, columns=["Date", "Open", "High", "Low", "Close", "Volume"])
    d.index = pd.to_datetime(d.pop("Date"))
    d["ort"] = d.Close.ewm(span=21, adjust=False).mean()
    d = d.tail(BAR)
    # yükselen mum içi boş, düşen dolu: renk ayırt edemeyen de okur
    mc = mpf.make_marketcolors(up=ZEMIN, down=ASAGI, edge={"up": YUKARI, "down": ASAGI}, wick={"up": YUKARI, "down": ASAGI},
                               volume={"up": "#1d6b50", "down": "#8a2f3d"})
    st = mpf.make_mpf_style(marketcolors=mc, facecolor=ZEMIN, figcolor=ZEMIN, edgecolor=IZGARA, gridcolor=IZGARA, gridstyle="-",
                            rc={"axes.labelcolor": SOLUK, "xtick.color": SOLUK, "ytick.color": SOLUK, "font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = mpf.plot(d, type="candle", volume=True, style=st, figsize=(9, 6.4), returnfig=True, ylabel="", ylabel_lower="",
                       addplot=mpf.make_addplot(d["ort"], color=ORT, width=1.6), datetime_format="%d.%m", xrotation=0,
                       panel_ratios=(5, 1), scale_padding={"left": .3, "right": .3, "top": 1.5, "bottom": .6})
    a, son, n = ax[0], float(d.Close.iloc[-1]), len(d)
    alt, ust = float(d.Low.min()), float(d.High.max())
    alt, ust = min([alt] + [s for _, s in seviyeler]), max([ust] + [s for _, s in seviyeler])
    a.set_ylim(alt - (ust - alt) * .06, ust + (ust - alt) * .06)
    etiket = [(son, f"Son {f2(son)}", YAZI)]
    for ad, s in seviyeler:
        a.axhline(s, color=STOP, lw=1.8, ls=(0, (5, 3)))
        etiket.append((s, f"{ad} {f2(s)}", STOP))
    # sağ kenarda üst üste binen etiketleri aç
    bosluk, y0 = (ust - alt) * .055, None
    for y, m, r in sorted(etiket):
        y = y if y0 is None else max(y, y0 + bosluk)
        a.text(1.012, y, m, transform=a.get_yaxis_transform(), color=r, va="center", ha="left", fontsize=11, fontweight="bold", clip_on=False)
        y0 = y
    for x in ax[2:]:                       # hacim ekseni: sayı değil biçim önemli
        x.set_yticks([])
        x.yaxis.get_offset_text().set_visible(False)
        x.set_ylabel("")
        for k in x.patches:                # mplfinance çubuk kenarını kendi renginde bırakıyor
            k.set_edgecolor(k.get_facecolor())
    for x in ax[:2]:
        x.set_position([.07, .235, .73, .635])
    for x in ax[2:]:
        x.set_position([.07, .065, .73, .16])
    a.yaxis.set_label_position("left")
    a.yaxis.tick_left()
    fig.text(.07, .935, t, color=YAZI, fontsize=20, fontweight="bold", ha="left")
    fig.text(.07, .895, f"Günlük mum, son {n} işlem günü ({cur}) · son bar {d.index[-1]:%d.%m.%Y}", color=SOLUK, fontsize=11, ha="left")
    fig.text(.97, .895, "mavi: EMA21 · turuncu: stop", color=SOLUK, fontsize=11, ha="right")
    fig.savefig(yol, dpi=130, facecolor=ZEMIN)
    matplotlib.pyplot.close(fig)
    return yol


def gonder(istekler, konu=None, etiket=""):
    """istekler: [{"t", "ad", "seviye"}] → hisse başına bir fotoğraf. Gönderilen sayısı; hiçbir hata dışarı çıkmaz."""
    grup = {}
    for g in istekler or []:
        grup.setdefault(g["t"], []).append((g["ad"], float(g["seviye"])))
    n = 0
    for t, sv in list(grup.items())[:EN_COK]:
        try:
            with tempfile.TemporaryDirectory() as k:
                yol = ciz(t, sv, barlar(t), os.path.join(k, "g.png"))
                yazi = f"{etiket}{t}: " + " · ".join(f"{ad} {common.CUR}{f2(s)}" for ad, s in sv)
                n += bool(common.send_photo_now(yol, yazi, konu))
        except Exception as ex:   # kütüphane yok, Yahoo yanıt vermedi...: metin zaten gitti
            print(f"[WARN] grafik {t}: {type(ex).__name__}")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("hisse")
    ap.add_argument("--seviye", type=float, help="verilmezse son 20 günün dibi")
    ap.add_argument("--ad", default="Stop")
    ap.add_argument("--out")
    ap.add_argument("--gonder", action="store_true")
    a = ap.parse_args(argv)
    b = barlar(a.hisse)
    s = a.seviye or min(x[3] for x in b[-20:])
    if a.gonder:
        n = gonder([{"t": a.hisse, "ad": a.ad, "seviye": s}], "rapor", "DENEME (gerçek uyarı değil) · ")
        print(f"gönderilen: {n}")
        return 0 if n else 1
    print(ciz(a.hisse, [(a.ad, s)], b, a.out or f"{a.hisse}.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
