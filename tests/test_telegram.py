"""Telegram: günde tek geçiş uyarısı, rapora eklenen satırlar, konu ve sessiz gönderim, konu silinince genele düşme."""
import json
from datetime import datetime, timezone

from conftest import write_json


class Yanit:
    def __init__(self, kod, veri=None):
        self.status_code, self._v = kod, veri or {}

    def json(self):
        return self._v


def kur(root, fiyat, tip="stop", seviye=100):
    bugun = datetime.now(timezone.utc).date().isoformat()
    write_json(root, "docs/teknik/data/salinim.json",
               [{"id": "AAA-01", "hisse": "AAA", "tip": tip, "fiyat": seviye, "emir": "x", "hafta": "h"},
                {"id": "AAA-02", "hisse": "AAA", "tip": "not", "fiyat": 1},
                {"id": "AAA-03", "hisse": "AAA", "tip": "not", "fiyat": 999}])
    write_json(root, "docs/teknik/data/meta.json", {"hisseler": {"AAA": {"pazar": "us", "atr": 10, "plan": bugun}}})
    write_json(root, "docs/data/quotes.json", {"quotes": {"AAA": {"c": fiyat}}})


def ham(root):
    p = root / "outbox.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_ayni_seviye_gunde_bir_kez_ve_yaklasti_mesaji_yok(load, tmp_path, outbox):
    m = load()
    for f in (103, 99, 101, 98, 102, 97):   # ilk tur durumu kaydeder; sonra üç kez aşağı geçiş
        kur(tmp_path, f)
        m.teknik_bildirim.main(["us"])
    msgs = ham(tmp_path)
    assert len(msgs) == 1 and "geçildi" in msgs[0]["text"]
    assert msgs[0]["konu"] == "stop" and msgs[0]["sessiz"] is False


def test_ertesi_gun_yeniden_uyarir(load, tmp_path, outbox):
    m = load()
    for f in (103, 99, 101):
        kur(tmp_path, f)
        m.teknik_bildirim.main(["us"])
    p = tmp_path / "docs/teknik/data/bildirim_durum_us.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["AAA-01"]["gecti"] = "2000-01-01"
    p.write_text(json.dumps(d), encoding="utf-8")
    kur(tmp_path, 99)
    m.teknik_bildirim.main(["us"])
    assert len(outbox()) == 2


def test_rapor_satirlari_yakin_ve_hala_gecili(load, tmp_path, outbox):
    m = load()
    kur(tmp_path, 103)
    s = m.teknik_bildirim.rapor_satirlari("us", {"AAA": {"c": 103}})
    assert len(s) == 1 and s[0].startswith("🔔") and "0,3 ATR" in s[0]
    assert m.teknik_bildirim.rapor_satirlari("us", {"AAA": {"c": 120}}) == []
    # monitor.apply_extended ön piyasa/kapanış sonrası kotasyonu ext="post" ile işaretler
    assert m.teknik_bildirim.rapor_satirlari("us", {"AAA": {"c": 103, "ext": "post"}}) == s
    for f in (103, 99):
        kur(tmp_path, f)
        m.teknik_bildirim.main(["us"])
    s = m.teknik_bildirim.rapor_satirlari("us", {"AAA": {"c": 98}})
    assert len(s) == 1 and "hâlâ geçili" in s[0]


def test_konu_sessiz_ve_silinen_konuda_genele_dusme(load, tmp_path, monkeypatch):
    m = load()
    monkeypatch.delenv("TELEGRAM_OUTBOX", raising=False)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    giden, kodlar = [], [200]
    monkeypatch.setattr(m.common.requests, "post", lambda url, json, timeout: giden.append(dict(json)) or Yanit(kodlar.pop(0)))
    assert m.common.send_telegram("a", konu="stop")          # konular açılmamış
    assert "message_thread_id" not in giden[0] and "disable_notification" not in giden[0]
    write_json(tmp_path, "telegram_konular.json", {"us": {"stop": 7}})
    kodlar[:] = [200]
    assert m.common.send_telegram("a", konu="stop", sessiz=True)
    assert giden[1]["message_thread_id"] == 7 and giden[1]["disable_notification"] is True
    kodlar[:] = [400, 200]
    assert m.common.send_telegram("a", konu="stop")
    assert giden[2]["message_thread_id"] == 7 and "message_thread_id" not in giden[3]


def test_flush_konu_ve_sessizi_tasir(load, tmp_path, outbox, monkeypatch):
    m = load()
    m.common.send_telegram("r", konu="rapor", sessiz=True)
    monkeypatch.setenv("PUSH_OK", "1")
    giden = []
    monkeypatch.setattr(m.common, "send_telegram_now", lambda *a: giden.append(a) or True)
    m.flush_outbox.main([])
    assert giden == [("r", "rapor", True)]


def test_konu_kurulumu(load, tmp_path, monkeypatch):
    m = load()
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    acik, n, ayar = [False], [], []

    def post(url, json, timeout):
        if url.endswith("getMe"):
            return Yanit(200, {"ok": True, "result": {"has_topics_enabled": acik[0]}})
        if url.endswith("setMySettings"):
            ayar.append(json)
            return Yanit(200, {"ok": True, "result": True})
        if not acik[0]:
            return Yanit(400, {"ok": False, "description": "chat is not a forum"})
        n.append(json["name"])
        return Yanit(200, {"ok": True, "result": {"message_thread_id": len(n)}})
    monkeypatch.setattr(m.telegram_konular.requests, "post", post)
    assert m.telegram_konular.main() == 1 and not (tmp_path / "telegram_konular.json").exists()
    acik[0] = True
    assert m.telegram_konular.main() == 0 and len(n) == 3
    assert ayar == [{"has_topics_enabled": True, "has_topic_sidebar": False}]   # yalnız kapalıyken
    assert m.common.konu_no("tarama") == 3 and m.common.konu_no("defter") == m.common.konu_no("rapor") == 2
    assert m.telegram_konular.main() == 0 and len(n) == 3    # ikinci çalışma yeni konu açmaz
