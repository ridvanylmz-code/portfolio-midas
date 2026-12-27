"""Borsa takvimi (tek kaynak): tam gün kapalı hafta içi günler. Yarım günler işlem günüdür. Her yıl sonunda güncelle.
Kullananlar: saat.py (tatilde iş tetiklemez), rejim.py, sektor_log.py, teknik/kod/merdiven.py (haftalık kapanış)."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TATIL = {
    'abd': {'2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05',
            '2027-09-06', '2027-11-25', '2027-12-24'},
    # Yarım günler (işlem var): 08.03 Ramazan arifesi, 28.10. 01.05, 15.05 (Kurban arifesi) ve 16.05 hafta sonu.
    'bist': {'2027-01-01', '2027-03-09', '2027-03-10', '2027-03-11', '2027-04-23', '2027-05-17', '2027-05-18', '2027-05-19',
             '2027-07-15', '2027-08-30', '2027-10-29'},
}
TZ = {'abd': ZoneInfo('America/New_York'), 'bist': ZoneInfo('Europe/Istanbul')}
KAPANIS = {'abd': (16, 20), 'bist': (18, 30)}   # kapanış + gecikmeli kaynak payı (yerel saat)


def islem_gunu(d, pazar):
    return d.weekday() < 5 and d.isoformat() not in TATIL[pazar]


def son_tamamlanan(pazar, now=None):
    """Kapanışı tamamlanmış son işlem günü (date)."""
    t = (now or datetime.now(timezone.utc)).astimezone(TZ[pazar])
    d = t.date()
    if (t.hour, t.minute) < KAPANIS[pazar]:
        d -= timedelta(days=1)
    while not islem_gunu(d, pazar):
        d -= timedelta(days=1)
    return d


def hafta_sonu_mu(d, pazar):
    """d, haftasının son işlem günü mü?"""
    return islem_gunu(d, pazar) and not any(islem_gunu(d + timedelta(days=i), pazar) for i in range(1, 5 - d.weekday()))


def gun(s):
    return date.fromisoformat(s[:10])
