#!/usr/bin/env python3
"""Bot sohbetinde konuları (başlıkları) açar, numaralarını telegram_konular.json'a yazar.

Bot için özel sohbet konuları kapalıysa önce onu açar (BotFather › Threaded Mode ile aynı ayar). Token/sohbet ortam değişkeninden okunur, yazdırılmaz.
Kullanım: MARKET=us|bist TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python scripts/telegram_konular.py
Var olan konu yeniden açılmaz. Konular kapalıysa Telegram reddeder, hiçbir şey yazılmaz; mesajlar eskisi gibi genele gider.
"""
import json
import os
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

KONULAR = {"stop": "🛑 Stop ve emirler", "rapor": "📊 Portföy ve defter"}
YALNIZ_US = {"tarama": "🔎 Tarama"}   # Casper özeti yalnız ana bota gider


def cagir(method, **veri):
    try:
        r = requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}", json=veri, timeout=15)
        d = r.json()
    except (requests.RequestException, ValueError) as ex:   # hata metni token'lı URL içerebilir: yalnız tür
        return None, type(ex).__name__
    return (d["result"], "") if d.get("ok") else (None, d.get("description", f"HTTP {r.status_code}"))


def main():
    pazar, chat = common.MARKET, os.environ.get("TELEGRAM_CHAT_ID")
    if not os.environ.get("TELEGRAM_BOT_TOKEN") or not chat:
        print("::error::Telegram bilgileri yok")
        return 1
    ben, hata = cagir("getMe")
    if not ben:
        print(f"::error::{pazar}: getMe: {hata}")
        return 1
    print({k: v for k, v in ben.items() if "topic" in k})
    beklenen = os.environ.get("BOT_ADI", "").strip()
    if beklenen:   # herkese açık kayda bot adı değil, yalnız eşleşme yazılır
        print(f"{pazar}: gönderen botun adı beklenenle {'AYNI' if ben.get('first_name', '').strip() == beklenen else 'FARKLI'}")
    # Yan panel kapalı: konular sağdaki panelde saklı kalmasın (Rıdvan, 25.12.2026)
    if not ben.get("has_topics_enabled") or ben.get("has_topic_sidebar"):   # BotFather'daki anahtar kaydolmadıysa aynı ayar API'den açılır
        ok, hata = cagir("setMySettings", has_topics_enabled=True, has_topic_sidebar=False)
        print(f"{pazar}: konu ayarı (yan panel kapalı) API'den {'yazıldı' if ok else 'yazılamadı: ' + hata}")
        yeni, _ = cagir("getMe")
        print({k: v for k, v in (yeni or {}).items() if "topic" in k})
    p = common.ROOT / common.F_KONULAR
    tum = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    kayit, rc = tum.setdefault(pazar, {}), 0
    for k, ad in {**KONULAR, **(YALNIZ_US if pazar == "us" else {})}.items():
        if k in kayit:
            continue
        t, hata = cagir("createForumTopic", chat_id=chat, name=ad)
        if t:
            kayit[k] = t["message_thread_id"]
            print(f"{pazar}: {ad} açıldı")
        else:
            print(f"::error::{pazar}: {ad}: {hata}")
            rc = 1
    if kayit:
        p.write_text(json.dumps(tum, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
