#!/usr/bin/env python3
"""Casper taramasının günlük kısa özeti: önceki taramaya göre yalnız yeni olanlar. Otomatik tarama (.github/workflows/casper-tarama.yml) kullanır.
  python3 casper/tarama_ozet.py <önceki son.csv> <özet çıktısı>     -> düz metin; yeni bir şey yoksa boş dosya
Tarama eksik veriyle çalıştıysa (EN_AZ hisseden az) hata koduyla durur, eski sonuç korunur."""
import os, re, sys
import pandas as pd

BURA = os.path.dirname(os.path.abspath(__file__)); EN_AZ = 520                      # olağan sayı 585
AD = {"1W": "Haftalık", "1D": "Günlük", "4h": "4 saat", "1h": "1 saat"}; COK = 8

def say(x): return (f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.2f}" if abs(x) >= 1 else f"{x:.4f}").replace(",", " ").replace(".", ",")

def yeniler(Y, E):
    """Y'de olup E'de aynı periyot, hisse, durum ve girişle bulunmayan satırlar."""
    k = lambda D: list(zip(D.periyot, D.pazar, D.hisse, D.durum, D.giris.round(3))); e = set(k(E)) if E is not None else set(); return Y[[x not in e for x in k(Y)]]

def ozet(Y, E, zaman=""):
    """Bütün listeden haftalık ve günlük yeni girişler; izlenen hisselerde her periyot, kırılım bekleyenler dahil (girişe en çok 1 ATR)."""
    N = yeniler(Y, E); g = N[(N.durum == "Yeni giriş") & N.periyot.isin(["1W", "1D"]) & ~N.izlenen]; i = N[N.izlenen & ((N.durum == "Yeni giriş") | (N.uzaklik_atr <= 1))]
    if g.empty and i.empty: return ""
    M = [f"Casper taraması{' · ' + zaman if zaman else ''}"]; satir = lambda r: f"{r.hisse}: giriş {say(r.giris)} · stop {say(r.stop)} · 1.00 {say(r.h100)}" + ("" if pd.isna(r.eski_giris) else f" · ⚠️ eski plan açık (giriş {say(r.eski_giris)}, stop {say(r.eski_stop)})")
    if len(i): M += ["", "İzlediğin hisseler"] + [f"{AD[r.periyot]} · {r.durum.lower()} · {satir(r)}" for r in i.sort_values(["hisse", "periyot"]).itertuples()]
    for tf in ("1W", "1D"):
        x = g[g.periyot == tf].sort_values(["puan", "guc_sirasi"], ascending=False)
        if len(x): M += ["", f"{AD[tf]} yeni giriş: {len(x)}"] + [satir(r) for r in x.head(COK).itertuples()] + ([f"ve {len(x) - COK} hisse daha"] if len(x) > COK else [])
    if g.eski_giris.notna().any() or i.eski_giris.notna().any(): M += ["", "Eski plan açık: grafik o planı izlemeyi sürdürür, yeni kurulum soluk çizilir. İkinci alım sayma."]
    return "\n".join(M) + "\n"

def main():
    eski, cikti = sys.argv[1:3]; m = open(f"{BURA}/tarama/son.md", encoding="utf-8").read(); n = int(re.search(r"· (\d+) hisse ·", m)[1])
    if n < EN_AZ: sys.exit(f"tarama eksik: {n} hisse (en az {EN_AZ}); sonuç yayınlanmadı")
    Y = pd.read_csv(f"{BURA}/tarama/son.csv"); E = pd.read_csv(eski) if os.path.exists(eski) else None
    s = ozet(Y, E, re.search(r"Tarama: ([\d.]+ [\d:]+)", m)[1]); open(cikti, "w", encoding="utf-8").write(s); print(s or "yeni bir şey yok")

if __name__ == "__main__":
    main()
