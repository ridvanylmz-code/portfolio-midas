"""Stop grafiği (deneme): anahtar kapalıyken hiçbir şey değişmez; açıkken metin önce gider, grafik hatası metni düşürmez."""
import json

import pytest


def kutu(root):
    p = root / "outbox.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


G = [{"t": "AAA", "ad": "Stop", "seviye": 10.0}]


@pytest.mark.parametrize("deger,var", [(None, False), ("0", False), ("1", True)])
def test_anahtar(load, tmp_path, outbox, monkeypatch, deger, var):
    monkeypatch.delenv("STOP_GRAFIK", raising=False)
    if deger is not None:
        monkeypatch.setenv("STOP_GRAFIK", deger)
    load().common.send_telegram("x", konu="stop", grafik=G)
    assert ("grafik" in kutu(tmp_path)[0]) is var


def test_metinler_once_grafik_hatasi_etkilemez(load, tmp_path, outbox, monkeypatch, capsys):
    monkeypatch.setenv("STOP_GRAFIK", "1")
    m = load()
    m.common.send_telegram("bir", konu="stop", grafik=G)
    m.common.send_telegram("iki", konu="stop")
    sira = []
    monkeypatch.setattr(m.common, "send_telegram_now", lambda t, *a: sira.append(t) or True)
    monkeypatch.setattr(m.grafik, "barlar", lambda t: sira.append("grafik") or 1 / 0)
    assert m.flush_outbox.main([]) == 0
    assert sira == ["bir", "iki", "grafik"] and "2/2 mesaj" in capsys.readouterr().out


def test_metin_gitmediyse_grafik_de_gitmez(load, tmp_path, outbox, monkeypatch):
    monkeypatch.setenv("STOP_GRAFIK", "1")
    m = load()
    m.common.send_telegram("bir", grafik=G)
    monkeypatch.setattr(m.flush_outbox.time, "sleep", lambda s: None)
    monkeypatch.setattr(m.common, "send_telegram_now", lambda *a: False)
    monkeypatch.setattr(m.grafik, "gonder", lambda *a: pytest.fail("çağrılmamalı"))
    m.flush_outbox.main([])


def test_yalniz_stop_cizgileri(load):
    ad = load().teknik_bildirim.grafik_adi
    assert ad({"tip": "stop", "emir": "1 porsiyon çekirdek sat (kapanış)"}) == "Çekirdek stop"
    assert ad({"tip": "uyari", "emir": "Merdiven 4 saat: kapanış altı"}) == "4 saat stop"
    assert ad({"tip": "uyari", "emir": "B hedefi 1 (uyarı)"}) is None and ad({"tip": "sat", "emir": "x"}) is None


def test_konu_silinmisse_fotograf_genele_duser(load, tmp_path, monkeypatch):
    m = load()
    (tmp_path / "telegram_konular.json").write_text('{"us": {"stop": 7}}')
    (tmp_path / "g.png").write_bytes(b"x")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t"); monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cagri = []

    def post(url, data, files, timeout):
        cagri.append(dict(data))
        return type("Y", (), {"status_code": 400 if "message_thread_id" in data else 200})()
    monkeypatch.setattr(m.common.requests, "post", post)
    assert m.common.send_photo_now(tmp_path / "g.png", "x", "stop") is True
    assert [("message_thread_id" in c) for c in cagri] == [True, False]
