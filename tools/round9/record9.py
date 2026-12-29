"""record9.py WORKDIR APP: what a click commits is in the typing history and
the learning once. The click is on the text itself, or on the margin."""
from r9 import *  # noqa
APP = sys.argv[2]
import ctypes.wintypes
start(); serve()
src = (R9.parent / 'round7' / 'private.py').read_text('utf-8')
exec(src[src.index('class BLOB'):src.index('def state(tag)')])
c = config()
c.run_with_you_typing_history = True; c.run_with_you_monthly_recap = True; c.use_live_conversion = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)


def state(tag):
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(40)
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(3)
    h = unseal(PROFILE / 'typing_history.dat'); r = unseal(PROFILE / 'monthly_recap.dat')
    say('HISTORY', tag, J(h)); say('RECAP', tag, J(r))
    say('MEMORY', tag, J(rows('app_conversion_memory.tsv')))
    return h or ''


P = Page(APP)
words = iter(['himawari', 'asagao', 'tanpopo', 'ajisai', 'suisenn', 'kosumosu', 'suzuran', 'kikyou', 'sumire',
              'botann', 'syakuyaku', 'nadesiko', 'rindou', 'yamabuki', 'kaede', 'hiiragi', 'nazuna', 'hakobe'])
left = []
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live')
    for f in ('i', 't', 'c'):
        for how in ('same', 'margin'):
            clean(P); press(*P.end_of(f)); time.sleep(0.6); CALLS.clear()
            typ(next(words)); time.sleep(1.2)
            if mode == 'conv': key(0x20, 0.9)
            was = val(f)
            press(*(at_char(P, f, 1) if how == 'same' else P.margin())); time.sleep(1.5)
            press(*P.margin()); time.sleep(0.8)
            left.append((f'{f}/{mode}/{how}', was, val(f)))
    time.sleep(2)
set_live(False)
for f in ('i', 't', 'c'):       # a candidate picked, then a click on the text: learned once each
    clean(P); press(*P.end_of(f)); time.sleep(0.6); CALLS.clear(); typ('kouenn'); time.sleep(1.0)
    for n in range(14):
        if shown() == '公演': break
        key(0x20, 0.6)
    say('PICK', f, shown()); press(*at_char(P, f, 1)); time.sleep(1.5); press(*P.margin()); time.sleep(0.8); say('FIELD', f, val(f))
h = state('end')
texts = [x.split('\t')[-1] for x in h.splitlines() if x and not x.startswith('#')]
for sid, was, now in left:
    say('R', sid, J(dict(was=was, field=now, in_history=''.join(texts).count(was))))
say('DONE record')
