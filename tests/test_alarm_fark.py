import json, os, subprocess, sys

KOK = os.path.join(os.path.dirname(__file__), '..', 'teknik')


def test_alarm_fark(tmp_path):
    yeni = [dict(sembol='NASDAQ:RKLB', yon='cross_up', fiyat=56.13, ad='RKLB 56,13 — Sat (v2.4 19.12)', mesaj=''),
            dict(sembol='NASDAQ:RKLB', yon='cross_down', fiyat=50.0, ad='RKLB 50,00 — Stop (v2.4 19.12)', mesaj='')]
    yf = tmp_path / 'yeni.json'; yf.write_text(json.dumps(yeni))
    liste = {'alerts': [
        dict(alert_id=1, name='RKLB 56,13 — Sat (v2.4 12.12)', symbol='NASDAQ:RKLB', active=True, condition_type='cross_up', threshold=56.13),
        dict(alert_id=2, name='RKLB 52,00 — Stop (v2.4 12.12)', symbol='NASDAQ:RKLB', active=True, condition_type='cross_down', threshold=52.0),
        dict(alert_id=3, name='Benim alarmım', symbol='NASDAQ:RKLB', active=True, condition_type='cross_up', threshold=70)]}
    lf = tmp_path / 'liste.json'; lf.write_text(json.dumps(liste))
    out = subprocess.run([sys.executable, os.path.join(KOK, 'haftalik.py'), 'alarm-fark', '--liste', str(lf), '--pazar', 'abd', '--yeni', str(yf)],
                         capture_output=True, text=True, check=True, env={**os.environ, 'TA_IS': str(tmp_path / 'is')}).stdout
    assert 'Aynı kalan (dokunma): 1' in out
    assert json.load(open(os.path.join(tmp_path, 'is', 'alarm_sil_abd.json'))) == [2]
    assert [x['fiyat'] for x in json.load(open(os.path.join(tmp_path, 'is', 'alarm_kur_abd.json')))] == [50.0]
