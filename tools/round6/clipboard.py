"""Item 4: a copy made in application A, the clock moved 11 minutes on (this
test machine only), then typing in another application B (a new Notepad)."""
import datetime
from lib import *  # noqa
import lib

start()
say(ps("Stop-Service w32time -Force; Get-Service w32time | % Status"))


def clip(s):
    say('set clipboard', J(s), ps(f"Set-Clipboard -Value '{s}'; Get-Clipboard"))


def later(minutes):
    say('clock', ps(f"Get-Date -Format s; Set-Date (Get-Date).AddMinutes({minutes}) | Out-Null; Get-Date -Format s").split())


def commit(a, keys, tag):
    """Types a sentence, Enter, and returns what is offered next."""
    lib.save_settings(); a.front()      # the next-word list is on (see lib)
    a.set(); m = len(CALLS); letters(keys); time.sleep(1.2); tap('enter'); time.sleep(1.6)
    out = CALLS[m:]
    offered = []
    for d, n, x in out:
        if d == 'out' and '"result"' in n: offered = json.loads(n).get('cands', [])
    sent = [x[5:] for d, n, x in out if x.startswith('clip=')]
    say('NEXT', tag, 'text', J(a.text()), 'sent clipboard', J(sorted(set(sent))), 'offered', J(offered), 'windows', len(cand_windows()))
    return offered


def reading(a, tag):
    """The copy history asked for by its reading."""
    a.set(); letters('kopi-'); time.sleep(0.8); m = len(CALLS)
    for _ in range(2): tap('space'); time.sleep(0.8)
    cands = []
    for d, n, x in CALLS[m:]:
        if d == 'out' and '"cands"' in n: cands = json.loads(n)['cands']
    say('HISTORY', tag, J(cands)); esc(); a.set()
    return cands


def first_app():
    a = lib.notepad(); lib.hook(a.pid); return a


OLD_COPIES = ['紫陽花の栞', '銀河鉄道の切符', '琥珀色の万年筆']
NEW_COPIES = ['真鍮の天秤', '硝子の風鈴', '藍染の手拭い']
CONTROL = ['桜貝の小箱', '雪解けの水音', '夕凪の灯台']
# control: no clock change - B right after A
for n, word in enumerate(CONTROL, 1):
    a = first_app(); clip(word)
    commit(a, 'ohayougozaimasu', f'control{n} A ({word})')
    b = lib.notepad(200, 420); lib.hook(b.pid)
    seen = [word in commit(b, k, f'control{n} B') for k in ('kyouhaiitennkidesu', 'yorosikuonegaisimasu', 'asitamoganbarimasu')]
    say('COPY control', n, word, 'offered in B (no clock change):', seen)
    a.close(); b.close()
# the copy is 11 minutes old when B is used
for n, word in enumerate(OLD_COPIES, 1):
    a = first_app(); clip(word)
    commit(a, 'ohayougozaimasu', f'old{n} A ({word})')
    later(11)
    b = lib.notepad(200, 420); lib.hook(b.pid)
    seen = []
    for k in ('kyouhaiitennkidesu', 'yorosikuonegaisimasu', 'asitamoganbarimasu'):
        got = commit(b, k, f'old{n} B'); seen.append(word in got)
    say('COPY 11-min-old', n, word, 'offered in B as just copied:', seen)
    hist = reading(b, f'old{n}')
    say('COPY 11-min-old', n, 'still in the history by reading:', word in hist)
    a.front(); got = commit(a, 'otukaresamadesu', f'old{n} A again')
    say('COPY 11-min-old', n, word, 'offered in A after:', word in got)
    a.close(); b.close()
# a fresh copy still comes
for n, word in enumerate(NEW_COPIES, 1):
    b = first_app(); commit(b, 'ohayougozaimasu', f'new{n} before')
    clip(word)
    got = commit(b, 'kyouhaiitennkidesu', f'new{n} after')
    if n == 1: shot(f'copy-{VER}-new', (100, 80, 900, 480))
    say('COPY fresh', n, word, 'offered:', word in got)
    b.close()
say('DONE copy')
