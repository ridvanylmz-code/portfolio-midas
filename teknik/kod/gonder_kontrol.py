#!/usr/bin/env python3
"""Kesin kuralların otomatik denetimi (CLAUDE.md › Otomatik denetim).

  pre-push            .githooks/pre-push çağırır (stdin: git'in ref satırları)
  aralik <eski> <yeni> GitHub Actions: yalnız dosya kuralları
  alarm               Claude Code PreToolUse: listede olmayan alarm silinecek/durdurulacaksa kullanıcıya sorar
"""
import glob, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANALIZ = re.compile(r'^(teknik/(veri|cfg)/|docs/teknik/data/)')
BOT = re.compile(r'^(state\.json$|docs/(bist/)?data/)')
GIZLI = re.compile(r'^teknik/is/|(^|/)\.env$')
TAHMIN = 'teknik/veri/pano_tahminler.json'


def git(*a, repo=REPO):
    r = subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def dosya_hatalari(commit, dosyalar):
    """Tek commit'in dosya listesi → hata metinleri."""
    h = [f'{commit}: {f} commit edilemez (kişisel/gizli dosya)' for f in dosyalar if GIZLI.search(f)]
    bot = [f for f in dosyalar if BOT.search(f)]
    if bot and any(ANALIZ.search(f) for f in dosyalar): h.append(f'{commit}: analiz commit\'inde bot verisi var ({", ".join(bot[:3])})')
    return h


def commit_hatalari(secim, repo=REPO):
    kod, c = git('rev-list', *secim, repo=repo)
    if kod: return [f'commit listesi okunamadı: {" ".join(secim)}']
    h = []
    for x in c.split():
        # silinenler hariç: yanlış girmiş gizli dosyayı kaldıran commit engellenmesin
        d = git('diff-tree', '--root', '--no-commit-id', '--name-only', '--diff-filter=d', '-r', x, repo=repo)[1].splitlines()
        h += dosya_hatalari(x[:7], d)
    return h


def main_hatalari(uzak_ref, yerel, uzak, repo=REPO):
    """main silinemez, geçmişi ezilemez."""
    if uzak_ref != 'refs/heads/main' or not uzak.strip('0'): return []
    if not yerel.strip('0'): return ['main dalı silinemez']
    if git('cat-file', '-e', uzak, repo=repo)[0] or git('merge-base', '--is-ancestor', uzak, yerel, repo=repo)[0]:
        return ['main geçmişi ezilir: önce `git pull --rebase origin main`']
    return []


def yeni_planlar(eski, yeni):
    """Yeni eklenen tahminlerin (tarih, hisse) çiftleri."""
    var = {t['id'] for t in eski}
    return sorted({(t['hafta'], t['hisse']) for t in yeni if t['id'] not in var})


def _tahmin(sha):
    kod, t = git('show', f'{sha}:{TAHMIN}')
    return json.loads(t) if not kod else []


def plan_hatalari(yerel):
    """Yeni analiz gönderiliyorsa planı `kontrol`den geçir. Plan bu makinede yoksa yalnız uyarır."""
    yeni = yeni_planlar(_tahmin('refs/remotes/origin/main'), _tahmin(yerel))
    planlar = {}
    for f in glob.glob(os.path.join(REPO, 'teknik', 'is', 'plan_*.json')):
        p = json.load(open(f))
        for h in p['hisseler']: planlar[(p['tarih'], h)] = f
    for t, h in yeni:
        if (t, h) not in planlar: print(f'UYARI: {t} {h} planı burada yok, `kontrol` çalıştırılamadı')
    h = []
    for f in sorted({planlar[k] for k in yeni if k in planlar}):
        r = subprocess.run([sys.executable, 'teknik/haftalik.py', 'kontrol', '--plan', f], cwd=REPO, capture_output=True, text=True)
        if r.returncode: h.append(f'kontrol temiz değil ({os.path.basename(f)}):\n{(r.stdout + r.stderr)[-1500:]}')
    return h


def test_hatalari():
    r = subprocess.run([sys.executable, '-m', 'pytest', '-q'], cwd=REPO, capture_output=True, text=True)
    return [f'testler geçmiyor:\n{(r.stdout + r.stderr)[-1500:]}'] if r.returncode else []


def bitir(h):
    for x in h: print('DENETİM HATASI:', x, file=sys.stderr)
    if h: sys.exit('Gönderilmedi: nedeni düzelt, denetimi atlama.')
    print('DENETİM: TEMİZ')


def pre_push(satirlar):
    for k in [k for k in os.environ if k.startswith('GIT_')]: del os.environ[k]   # testlerdeki geçici repolar etkilenmesin
    h, is_var = [], False
    for s in satirlar:
        _, yerel, uzak_ref, uzak = s.split()
        h += main_hatalari(uzak_ref, yerel, uzak)
        if not yerel.strip('0') or not git('rev-list', '-n1', yerel, '--not', '--remotes=origin')[1]: continue
        is_var = True
        h += commit_hatalari([yerel, '--not', '--remotes=origin']) + plan_hatalari(yerel)
    if is_var and not h: h = test_hatalari()
    bitir(list(dict.fromkeys(h)))


def alarm_karari(ids, izinli):
    """None = serbest; metin = kullanıcıya sorulacak neden."""
    dis = [i for i in ids or [] if i not in izinli]
    if ids and not dis: return None
    return f'{len(dis) if ids else "Kimliği belirsiz"} alarm Claude\'un silme listesinde (alarm-fark) yok; Rıdvan\'ın kendi alarmı olabilir: {dis[:10]}'


def alarm():
    ids = (json.load(sys.stdin).get('tool_input') or {}).get('alert_ids')
    izinli = {i for f in glob.glob(os.path.join(REPO, 'teknik', 'is', 'alarm_sil_*.json')) for i in json.load(open(f))}
    n = alarm_karari(ids, izinli)
    if n: print(json.dumps(dict(hookSpecificOutput=dict(hookEventName='PreToolUse', permissionDecision='ask', permissionDecisionReason=n)), ensure_ascii=False))


if __name__ == '__main__':
    k = sys.argv[1]
    if k == 'pre-push': pre_push([s for s in sys.stdin.read().splitlines() if s.strip()])
    elif k == 'aralik': bitir(commit_hatalari([sys.argv[3], '^' + sys.argv[2]] if sys.argv[2].strip('0') else ['-n1', sys.argv[3]]))
    elif k == 'alarm': alarm()
    else: sys.exit(__doc__)
