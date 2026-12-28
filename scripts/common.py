"""Ortak yardımcılar: dosya I/O, hesaplamalar, uyarılar, Telegram, şifreli kasa."""
import base64
import html
import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(os.environ.get("PORTFOLIO_ROOT") or Path(__file__).resolve().parent.parent)
TICKER_RE = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")

# Piyasa seçimi: MARKET=bist -> BIST kopyası (ayrı portföy/geçmiş/durum dosyaları, ₺, docs/bist/data).
# Varsayılan (MARKET boş/us) ABD yapısıdır ve davranışı değişmez.
# Portföy ve geçmiş TEK kopya olarak herkese açık veri klasöründe durur (şifreli); state.json kökte kalır.
# Eski kök kopyalar (portfolio.json, history.json, bist/...) migrate_legacy() ile ilk çalışmada taşınır.
MARKET = (os.environ.get("MARKET") or "us").strip().lower()
if MARKET == "bist":
    F_STATE = "bist/state.json"
    DATA_DIR, CUR = "docs/bist/data", "₺"
else:
    F_STATE = "state.json"
    DATA_DIR, CUR = "docs/data", "$"
F_PORTFOLIO, F_HISTORY = f"{DATA_DIR}/portfolio.json", f"{DATA_DIR}/history.json"
LEGACY_FILES = {"portfolio.json": "docs/data/portfolio.json", "history.json": "docs/data/history.json",
                "bist/portfolio.json": "docs/bist/data/portfolio.json", "bist/history.json": "docs/bist/data/history.json"}


# ---------------------------------------------------------------- şifreli kasa
# Repo ve GitHub Pages herkese açık. Adet/maliyet/nakit/işlem içeren dosyalar PORTFOLIO_KEY (GitHub secret,
# mini uygulamada girilen parola) ile AES-256-GCM şifrelenir; anahtar PBKDF2-SHA256 ile parolanın türevidir.
# Dosya adları değişmez, içerik {"vault": 1, ...} zarfıdır. Tarayıcı tarafı: docs/vault.js (WebCrypto, aynı biçim).
# Anahtar tanımlı değilse eski davranış (düz JSON) sürer; tanımlanınca ilk yazımda dosyalar şifrelenir.
SECRET_FILES = {F_PORTFOLIO, F_HISTORY, F_STATE}
VAULT_ITER = 600_000
_KEYS = {}      # (parola, salt, iter) -> türetilmiş anahtar (aynı çalışmada tekrar türetme olmasın)
_SAVE_SALT = os.urandom(16)   # yalnız yeni (daha önce şifreli olmayan) dosyalar için; mevcut dosya kendi tuzunu korur


class VaultError(RuntimeError):
    pass


def vault_key():
    return (os.environ.get("PORTFOLIO_KEY") or "").strip()


def is_vault(d):
    return isinstance(d, dict) and d.get("vault") == 1


def _derive(passphrase, salt, iters):
    k = (passphrase, salt, iters)
    if k not in _KEYS:
        import hashlib
        _KEYS[k] = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, iters, 32)
    return _KEYS[k]


def vault_encrypt(obj, passphrase, salt=None, iters=VAULT_ITER):
    """salt verilmezse yeni dosya tuzu kullanılır. Mevcut dosyanın tuzu/iter'i korunur ki tarayıcıdaki
    türetilmiş anahtar (parola değil) yeniden yazımdan sonra da geçerli kalsın. Aynı tuz + her yazımda taze
    rastgele 96 bit IV, bu yazım hacminde (günde birkaç yüz yazım) AES-GCM için güvenlidir (IV çakışma olasılığı ihmal edilebilir)."""
    salt = salt or _SAVE_SALT
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    plain = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ct = AESGCM(_derive(passphrase, salt, iters)).encrypt(iv, plain, None)
    b = lambda x: base64.b64encode(x).decode()  # noqa: E731
    return {"vault": 1, "alg": "AES-256-GCM", "kdf": "PBKDF2-SHA256", "iter": iters,
            "salt": b(salt), "iv": b(iv), "data": b(ct)}


def vault_decrypt(env, passphrase):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        salt, iv, ct = (base64.b64decode(env[k]) for k in ("salt", "iv", "data"))
        plain = AESGCM(_derive(passphrase, salt, int(env["iter"]))).decrypt(iv, ct, None)
    except InvalidTag:
        raise VaultError("Şifreli dosya çözülemedi: PORTFOLIO_KEY yanlış") from None
    return json.loads(plain.decode("utf-8"))


# ---------------------------------------------------------------- dosya I/O
def path(name):
    return ROOT / name


def load_json(name, default=None):
    p = path(name)
    if not p.exists():
        return default
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    if is_vault(data):
        key = vault_key()
        if not key:
            raise VaultError(f"{name} şifreli; PORTFOLIO_KEY secret'ı bu iş akışına verilmeli")
        data = vault_decrypt(data, key)
    return data


def save_json(name, data):
    """Atomik yazım: yarım dosya kalmasın. Hassas dosyalar anahtar varsa şifreli yazılır."""
    p = path(name)
    if str(name) in SECRET_FILES and vault_key():
        # İçerik değişmediyse yazma: rastgele IV yüzünden her yazım dosyayı (ve commit'i) değiştirirdi (depo şişmesi).
        salt, iters = None, VAULT_ITER
        try:
            if p.exists():
                with open(p, encoding="utf-8") as f:
                    old = json.load(f)
                if is_vault(old):  # mevcut dosyanın tuzunu ve iter'ini koru (yalnız IV tazelenir)
                    salt, iters = base64.b64decode(old["salt"]), int(old["iter"])
                if load_json(name) == data:
                    return
        except (VaultError, ValueError, OSError, KeyError, TypeError):
            pass
        data = vault_encrypt(data, vault_key(), salt, iters)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            if is_vault(data):
                json.dump(data, f, indent=1)
            else:
                json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, p)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def migrate_legacy():
    """Kökteki eski portfolio/history kopyaları varsa YETKİLİDİR: ham içerik (şifreli zarf olduğu gibi, çözülmeden)
    docs kopyasının üstüne yazılır, sonra eski dosya silinir. Tek kopya kuralı (B7). Dönüş: taşınan dosyalar."""
    moved = []
    for old, new in LEGACY_FILES.items():
        src = path(old)
        if not src.exists():
            continue
        raw = src.read_bytes()
        dst = path(new)
        dst.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=dst.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
            os.replace(tmp, dst)
        except Exception:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        src.unlink()
        moved.append(old)
        print(f"[migrate] {old} -> {new}")
    return moved


def load_portfolio():
    migrate_legacy()
    data = load_json(F_PORTFOLIO)
    if data is None:
        raise FileNotFoundError(f"{F_PORTFOLIO} bulunamadı")
    # Eski şema: "cash_reserve". Tek anahtara ("cash") taşı ki bayat kopya kalmasın.
    data["cash"] = float(data.get("cash", data.get("cash_reserve", 0)))
    data.pop("cash_reserve", None)
    data.setdefault("portfolio", {})
    data.setdefault("watchlist", [])
    data.setdefault("alerts", {})
    data.setdefault("position_levels", {})
    data.setdefault("buy_zones", {})
    data.setdefault("monthly_target", 0)
    for t, pos in data["portfolio"].items():
        if not TICKER_RE.match(t):
            raise ValueError(f"Geçersiz ticker: {t}")
        if not (pos["shares"] > 0 and pos["cost_basis"] > 0):
            raise ValueError(f"{t}: shares ve cost_basis > 0 olmalı")
    return data


def load_history():
    migrate_legacy()
    h = load_json(F_HISTORY, {}) or {}
    h.setdefault("transactions", [])
    h.setdefault("snapshots", [])
    return h


def sync_public():
    """Portföy/geçmiş zaten herkese açık veri klasöründe (tek kopya); burada yalnız sembol dosyaları yazılır.
    symbols.json: diğer iş akışları (intraday/technicals) için yalnızca sembol listesi; adet/maliyet içermez,
    pozisyon ile izleme listesi ayrılmadan alfabetik yazılır.
    holdings.json: yalnız eldeki sembollerin sıralı listesi (tutar yok), pozisyon momentum kontrolü için."""
    migrate_legacy()
    ensure_encrypted()
    pf = load_json(F_PORTFOLIO)
    if pf is not None:
        held = sorted(pf.get("portfolio", {}))
        syms = sorted(set(held) | set(pf.get("watchlist", [])))
        save_json(f"{DATA_DIR}/symbols.json", {"tickers": syms})
        try:   # liste aynıysa ve dosya 1 günden yeniyse yazma (her çalışmada yalnız zaman damgası için commit olmasın;
            # skill 7 günden eski dosyayı yok saydığı için damga günde bir tazelenir)
            old = load_json(f"{DATA_DIR}/holdings.json") or {}
            age = datetime.now(timezone.utc) - datetime.fromisoformat(old["updated"])
            same = old.get("holdings") == held and age.total_seconds() < 86400
        except (ValueError, OSError, KeyError, TypeError):
            same = False
        if not same:
            save_json(f"{DATA_DIR}/holdings.json", {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                                    "holdings": held})


def ensure_encrypted():
    """Anahtar tanımlıyken diskte düz kalmış hassas dosya varsa şifreli yeniden yaz (ilk geçiş)."""
    if not vault_key():
        return
    for name in sorted(SECRET_FILES):
        p = path(name)
        if not p.exists():
            continue
        with open(p, encoding="utf-8") as f:
            raw = json.load(f)
        if not is_vault(raw):
            save_json(name, raw)
            print(f"[vault] {name} şifrelendi")


def public_symbols(data_dir=None):
    """Sembol listesi (şifre gerektirmez): symbols.json, yoksa düz portfolio.json."""
    d = data_dir or DATA_DIR
    s = load_json(f"{d}/symbols.json")
    if s and s.get("tickers"):
        return list(s["tickers"])
    try:
        pf = load_json(f"{d}/portfolio.json", {}) or {}
    except VaultError:
        return []
    return list(dict.fromkeys(list(pf.get("portfolio", {})) + list(pf.get("watchlist", []))))


# ------------------------------------------------------------- hesaplamalar
def pct(a, b):
    return (a / b * 100) if b else 0.0


def valid_quote(q):
    try:
        return bool(q) and float(q.get("c") or 0) > 0
    except (TypeError, ValueError):
        return False


def position_metrics(shares, cost_basis, quote):
    price = float(quote["c"])
    prev = float(quote.get("pc") or price)
    value = shares * price
    cost = shares * cost_basis
    return {
        "price": price,
        "prev_close": prev,
        "value": value,
        "cost": cost,
        "pnl": value - cost,
        "pnl_pct": pct(value - cost, cost),
        "day_pnl": shares * (price - prev),
        "day_pct": pct(price - prev, prev),
    }


def summarize(portfolio, quotes):
    positions, missing = [], []
    value = cost = day_pnl = prev_value = 0.0
    for t, pos in portfolio["portfolio"].items():
        q = quotes.get(t)
        if not valid_quote(q):
            missing.append(t)
            continue
        m = position_metrics(pos["shares"], pos["cost_basis"], q)
        m.update(ticker=t, shares=pos["shares"], cost_basis=pos["cost_basis"],
                 stale=bool(q.get("stale")))
        positions.append(m)
        value += m["value"]
        cost += m["cost"]
        day_pnl += m["day_pnl"]
        prev_value += pos["shares"] * m["prev_close"]
    cash = portfolio["cash"]
    total = value + cash
    for m in positions:
        m["weight"] = pct(m["value"], total)
    return {
        "positions": positions,
        "positions_value": value,
        "cost": cost,
        "cash": cash,
        "total_value": total,
        "pnl": value - cost,
        "pnl_pct": pct(value - cost, cost),
        "day_pnl": day_pnl,
        "day_pct": pct(day_pnl, prev_value),
        "cash_pct": pct(cash, total),
        "missing": missing,
    }


def levels_for(portfolio, ticker):
    """Stop / hedef fiyatı: pozisyona özel seviye varsa o, yoksa maliyet ± yüzde."""
    pos = portfolio["portfolio"][ticker]
    custom = portfolio["position_levels"].get(ticker, {})
    a = portfolio["alerts"]
    stop = custom.get("stop_loss")
    target = custom.get("target")
    if stop is None and a.get("stop_loss_pct") is not None:
        stop = pos["cost_basis"] * (1 + a["stop_loss_pct"] / 100)
    if target is None and a.get("target_pct") is not None:
        target = pos["cost_basis"] * (1 + a["target_pct"] / 100)
    return stop, target


TRAIL_MIN_STEP = 0.005      # stop en az fiyatın %0,5'i kadar yükselecekse taşınır (gürültü/commit seli olmasın)
TRAIL_MAX_AGE_DAYS = 5      # piyasa verisi bundan eskiyse stop taşınmaz (hafta sonu + tatil payı)


def trail_stops(portfolio, quotes, market, today, market_open=None):
    """Tam otomatik takip eden stop: eldeki her hisse için stop = max(kayıtlı stop, ATR stop). YALNIZCA YUKARI.

    ATR stop: market.json / market-bist.json içindeki `stop_atr` (kapanış − 2×ATR). Kurallar:
    - YALNIZ piyasa kapalıyken (market_open is False) ve tamamlanmış günlük kapanış fiyatıyla taşınır; seans içinde
      ya da piyasa durumu bilinmiyorsa (None) hiçbir şey yapılmaz (gün içi dalgalanma stopu yukarı kilitlemesin);
    - veri bayatsa (`updated` > TRAIL_MAX_AGE_DAYS gün) ya da hissenin satırı `stale` ise dokunulmaz;
    - güncel fiyat alınamadıysa (quotes'ta yok) dokunulmaz; yeni stop fiyatın en az %0,5 altında olmalı
      (gün içi düşüşte anında tetiklenmesin) ve hedefin altında kalmalı;
    - kayıtlı (ya da maliyet -%X varsayılan) stoptan en az TRAIL_MIN_STEP·fiyat yüksek değilse taşınmaz;
    - position_levels[T]["trail"] == False ise o hisse atlanır (update-position: trail_off).
    portfolio yerinde güncellenir; dönen liste alarm metinleridir ({key, text, once, t, old, new})."""
    if market_open is not False:
        return []
    if not market or not isinstance(market.get("stocks"), dict):
        return []
    try:
        age = (today - datetime.fromisoformat(str(market.get("updated"))).date()).days
    except (TypeError, ValueError):
        return []
    if age > TRAIL_MAX_AGE_DAYS:
        return []
    out = []
    for t in list(portfolio["portfolio"]):
        lv = portfolio["position_levels"].get(t) or {}
        if lv.get("trail") is False:
            continue
        row = market["stocks"].get(t)
        q = quotes.get(t)
        if not row or row.get("stale") or not valid_quote(q):
            continue
        try:
            new, price = float(row.get("stop_atr")), float(q["c"])
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(new) and math.isfinite(price)) or price <= 0:
            continue
        if not (0.5 * price <= new <= price * (1 - TRAIL_MIN_STEP)):
            continue
        cur, target = levels_for(portfolio, t)
        cur = float(cur) if cur is not None else 0.0
        if target is not None and new >= float(target):
            continue
        # Kullanıcı stop girmediyse ve varsayılan stop (maliyet −%X) zaten fiyatın üstünde kaldıysa (pozisyon girildiği
        # gün maliyetinden çok aşağıdaydı) "yalnız yukarı" kuralı uygulanmaz: stop ATR seviyesine ilk kez ayarlanır.
        unset_above = (lv.get("stop_loss") is None) and cur >= price * (1 - TRAIL_MIN_STEP)
        if not unset_above and new < cur + price * TRAIL_MIN_STEP:
            continue
        new = round(new, 4)
        portfolio["position_levels"].setdefault(t, {}).update(stop_loss=new, stop_auto=today.isoformat())
        was = f"{CUR}{cur:,.2f}" if cur > 0 else "yok"
        verb = "stop ATR seviyesine çekildi" if unset_above else "stop yükseltildi"
        out.append({"key": f"{t}:trail:{new}", "once": True, "t": t, "old": cur, "new": new,
                    "text": f"🔼 {t} {verb}: {was} → {CUR}{new:,.2f} (ATR takip; fiyat {CUR}{price:,.2f})"})
    return out


def reset_broken_stops(portfolio, quotes, market, today, market_open=None, only=None):
    """Kırılmış stopları güncel seviyeye indirir (update-position: stop_reset; Rıdvan 28.12.2026).

    Yalnız son TAMAMLANMIŞ günlük kapanış kayıtlı stopu kırdıysa (kapanış ≤ stop) çalışır; kırılmamış stopa
    dokunulmaz. Yeni stop = o kapanış − 2×ATR (market*.json). Seans açıkken kapanış = kotasyondaki `pc`.
    Dönüş: (değişenler [{t, old, new, close}], atlananlar [(t, neden)])."""
    try:
        age = (today - datetime.fromisoformat(str((market or {}).get("updated"))).date()).days
    except (TypeError, ValueError):
        raise ValueError("Piyasa verisi okunamadı; stoplar yenilenmedi")
    if age > TRAIL_MAX_AGE_DAYS:
        raise ValueError(f"Piyasa verisi {age} günlük; stoplar yenilenmedi")
    done, skipped = [], []
    for t in [only] if only else list(portfolio["portfolio"]):
        lv = portfolio["position_levels"].get(t) or {}
        cur, _ = levels_for(portfolio, t)
        row, q = (market.get("stocks") or {}).get(t) or {}, quotes.get(t) or {}
        if cur is None:
            continue
        try:
            last = float(q.get("c") or row["close"])
            close = float(q["pc"]) if market_open else last
            new = round(close - (float(row["close"]) - float(row["stop_atr"])), 4)   # kapanış − 2×ATR
        except (KeyError, TypeError, ValueError):
            skipped.append((t, "fiyat/ATR verisi yok"))
            continue
        if not all(math.isfinite(x) for x in (last, close, new)) or row.get("stale"):
            skipped.append((t, "veri eski"))
            continue
        if close > cur:
            continue
        if lv.get("trail") is False and not only:
            skipped.append((t, "stop elle yönetiliyor"))
            continue
        if not 0.5 * close <= new <= last * (1 - TRAIL_MIN_STEP):
            skipped.append((t, "yeni seviye fiyata uymuyor"))
            continue
        portfolio["position_levels"].setdefault(t, {}).update(stop_loss=new, stop_auto=today.isoformat())
        done.append({"t": t, "old": float(cur), "new": new, "close": close})
    return done, skipped


def zone_of(portfolio, t):
    """Alım bölgesi: eski biçim sayı (= fiyat ≤ değer) ya da {"below": x, "above": y}."""
    z = (portfolio.get("buy_zones") or {}).get(t)
    if z is None:
        return {}
    if isinstance(z, (int, float)):
        return {"below": float(z)}
    return {k: float(v) for k, v in z.items() if k in ("below", "above") and v is not None}


def check_alerts(portfolio, fresh_quotes, market_open=None):
    """Alarmlar. "Günlük hareket" alarmı yalnız piyasa açıkken (market_open is True) üretilir: kapalıyken
    kotasyondaki dp dünkü seansa aittir. Stop/hedef/bölge alarmları piyasa durumundan bağımsızdır."""
    out = []
    # İzleme listesi alım bölgeleri: geri çekilme (fiyat ≤ below) ya da kırılım (fiyat ≥ above)
    for t in list(dict.fromkeys(list(portfolio.get("watchlist", [])) + list(portfolio.get("buy_zones", {})))):
        q = fresh_quotes.get(t)
        z = zone_of(portfolio, t)
        if not z or not valid_quote(q):
            continue
        price = float(q["c"])
        if "below" in z and price <= z["below"]:
            out.append({"key": f"{t}:zone_below:{z['below']}",
                        "text": f"🎯 {t} alım bölgesinde (geri çekilme): {CUR}{price:.2f} ≤ {CUR}{z['below']:.2f}"})
        if "above" in z and price >= z["above"]:
            out.append({"key": f"{t}:zone_above:{z['above']}",
                        "text": f"🚀 {t} kırılım seviyesini geçti: {CUR}{price:.2f} ≥ {CUR}{z['above']:.2f}"})
    move = portfolio["alerts"].get("daily_move_pct")
    for t in portfolio["portfolio"]:
        q = fresh_quotes.get(t)
        if not valid_quote(q):
            continue
        price = float(q["c"])
        stop, target = levels_for(portfolio, t)
        if stop is not None and price <= stop:
            # once: aynı stop seviyesi bir kez bildirilir; fiyat stopun üstüne dönerse monitor yeniden kurar
            out.append({"key": f"{t}:stop:{stop:.4f}", "once": True, "t": t, "text": f"🛑 {t} stop seviyesinde: {CUR}{price:.2f} (stop {CUR}{stop:.2f})",
                        "grafik": {"t": t, "ad": "Stop", "seviye": stop}})
        if target is not None and price >= target:
            out.append({"key": f"{t}:target", "text": f"🎯 {t} hedefe ulaştı: {CUR}{price:.2f} (hedef {CUR}{target:.2f})"})
        dp = q.get("dp")
        if market_open is True and move and dp is not None and abs(dp) >= move:
            side = "up" if dp > 0 else "down"
            out.append({"key": f"{t}:move_{side}", "text": f"⚡ {t} günlük %{dp:+.2f} hareket ({CUR}{price:.2f})"})
    return out


# ----------------------------------------------------------------- Telegram
def _chunks(text, limit=3900):
    """4096 sınırı: satır sınırında böl (HTML etiketi ortadan kesilmesin)."""
    out, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > limit and cur:
            out.append(cur)
            cur = ""
        cur = (cur + "\n" + line) if cur else line[:limit]
    if cur:
        out.append(cur)
    return out or [""]


F_KONULAR = "telegram_konular.json"   # {"us": {"stop": <konu no>, ...}, "bist": {...}}; scripts/telegram_konular.py yazar


def konu_no(konu):
    """Bot sohbetindeki konunun numarası; konular açılmamışsa None (mesaj sohbetin geneline gider)."""
    if not konu:
        return None
    konu = "rapor" if konu == "defter" else konu   # Rıdvan, 25.12.2026: az mesajlı başlıklar birleşik
    try:
        return (json.loads((ROOT / F_KONULAR).read_text(encoding="utf-8")).get(MARKET) or {}).get(konu)
    except (OSError, ValueError, AttributeError):
        return None


def send_telegram(text, konu=None, sessiz=False, grafik=None):
    """TELEGRAM_OUTBOX tanımlıysa mesaj dosyaya yazılır; iş akışı veriyi push ettikten SONRA
    scripts/flush_outbox.py ile gönderir (kaydedilmemiş işlem için 'güncellendi' denmesin).
    konu: stop | rapor | tarama | defter; sessiz: telefonda ses çıkarmadan gelir.
    grafik: [{"t", "ad", "seviye"}] → metinden sonra mum grafiği (scripts/grafik.py; yalnız STOP_GRAFIK=1 ve giden kutusuyla)."""
    box = os.environ.get("TELEGRAM_OUTBOX")
    if box:
        with open(box, "a", encoding="utf-8") as f:
            m = {"text": text, "konu": konu, "sessiz": sessiz}
            if grafik and os.environ.get("STOP_GRAFIK", "0").strip() == "1":
                m["grafik"] = grafik
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
        return True
    return send_telegram_now(text, konu, sessiz)


def send_telegram_now(text, konu=None, sessiz=False):
    ok = True
    for part in _chunks(text):
        ok = _send_one(part, konu_no(konu), sessiz) and ok
    return ok


def _send_one(text, thread=None, sessiz=False):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[WARN] Telegram bilgileri yok; mesaj gönderilmedi.")
        return False
    body = {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if sessiz:
        body["disable_notification"] = True
    if thread:
        body["message_thread_id"] = thread
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=body, timeout=15)
        if r.status_code == 400 and thread:   # konu silinmiş ya da kapatılmış: mesaj kaybolmasın, genele gitsin
            print("[WARN] Telegram konusu bulunamadı; mesaj genele gönderiliyor.")
            body.pop("message_thread_id")
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=body, timeout=15)
        if r.status_code != 200:
            # URL token içerir; sadece durum kodunu yaz
            print(f"[WARN] Telegram HTTP {r.status_code}")
            return False
        return True
    except requests.RequestException as e:
        print(f"[WARN] Telegram hatası: {type(e).__name__}")
        return False


def send_photo_now(path, caption="", konu=None):
    """Sessiz fotoğraf (metin uyarısı sesi zaten verdi). Konu yoksa genele düşer."""
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[WARN] Telegram bilgileri yok; fotoğraf gönderilmedi.")
        return False
    body = {"chat_id": chat, "caption": caption[:1000], "disable_notification": "true"}
    if konu_no(konu):
        body["message_thread_id"] = str(konu_no(konu))
    try:
        for _ in range(2):
            with open(path, "rb") as f:
                r = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", data=body, files={"photo": f}, timeout=30)
            if r.status_code != 400 or not body.pop("message_thread_id", None):
                break
        if r.status_code != 200:
            print(f"[WARN] Telegram foto HTTP {r.status_code}")
        return r.status_code == 200
    except requests.RequestException as ex:
        print(f"[WARN] Telegram foto hatası: {type(ex).__name__}")
        return False


def e(s):
    return html.escape(str(s))


def finite_positive(x, name):
    try:
        x = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{name} sayı olmalı")
    if not math.isfinite(x) or x <= 0:
        raise ValueError(f"{name} > 0 olmalı")
    return x


def perf_summary(history, total_value, today_iso):
    """Rapor satırı: Hafta / Ay / Yıl kazancı ($) ve zaman ağırlıklı getiri (%), para giriş-çıkışından arındırılmış."""
    # değeri 0/boş kayıtlar (portföy girilmeden önceki) yok sayılır: docs/perf.js series() ile aynı kural
    snaps = sorted((s for s in history.get("snapshots", []) if (s.get("value") or 0) > 0), key=lambda s: s["date"])
    if not snaps:
        return None
    snaps = [s for s in snaps if s["date"] != today_iso] + [{"date": today_iso, "value": total_value}]
    if len(snaps) < 2:
        return None
    flows = {}
    for tx in history.get("transactions", []):
        if tx.get("undone") or tx.get("action") not in ("deposit", "withdraw"):
            continue
        flows[tx["date"]] = flows.get(tx["date"], 0) + (tx["amount"] if tx["action"] == "deposit" else -tx["amount"])
    idx, out_idx, fl = 1.0, [1.0], [0.0]
    for i in range(1, len(snaps)):
        f = sum(v for d, v in flows.items() if snaps[i - 1]["date"] < d <= snaps[i]["date"])
        prev = snaps[i - 1]["value"]
        idx *= ((snaps[i]["value"] - f) / prev) if prev else 1
        out_idx.append(idx)
        fl.append(f)
    from datetime import date, timedelta
    t = date.fromisoformat(today_iso)
    # dönem başlangıcı = o güne ya da öncesine ait son kayıt (docs/perf.js period() ile aynı): hafta t−7, ay/yıl önceki dönem sonu
    marks = {"Hafta": (t - timedelta(days=7)).isoformat(), "Ay": (date(t.year, t.month, 1) - timedelta(days=1)).isoformat(),
             "Yıl": date(t.year - 1, 12, 31).isoformat()}
    res = {}
    for k, d0 in marks.items():
        j = max([i for i, s in enumerate(snaps) if s["date"] <= d0] or [0])
        if j >= len(snaps) - 1:
            continue
        gain = snaps[-1]["value"] - snaps[j]["value"] - sum(fl[j + 1:])
        res[k] = {"gain": gain, "twr": (out_idx[-1] / out_idx[j] - 1) * 100}
    return res or None
