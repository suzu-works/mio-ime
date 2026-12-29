"""record.py WORKDIR APP: texts left by a click on the margin (and by going on
to come back) are in the typing history, the recap and the learning once."""
from r8 import *  # noqa
APP = sys.argv[2]
import ctypes.wintypes
start(); serve()
src = (R8.parent / 'round7' / 'private.py').read_text('utf-8')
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
state('start')
words = iter(['himawari', 'asagao', 'tanpopo', 'ajisai', 'suisenn', 'kosumosu', 'suzuran', 'kikyou', 'sumire',
              'botann', 'syakuyaku', 'nadesiko', 'rindou', 'yamabuki', 'kaede', 'hiiragi', 'nazuna', 'hakobe'])
left = []
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live')
    for f in ('i', 't', 'c'):
        for how in ('back', 'other'):
            clean(P); press(*P.end_of(f)); time.sleep(0.6); CALLS.clear()
            typ(next(words)); time.sleep(1.2)
            if mode == 'conv': key(0x20, 0.9)
            was = val(f); press(*P.margin()); time.sleep(1.2)
            press(*(P.end_of(f) if how == 'back' else P.end_of('o'))); time.sleep(1.0)
            key(0x25, 0.3); press(*P.margin()); time.sleep(0.8)
            left.append((f'{f}/{mode}/{how}', was, val(f)))
    time.sleep(2)
set_live(False)
for f in ('i', 't', 'c'):       # a candidate picked and left there: learned once
    clean(P); press(*P.end_of(f)); time.sleep(0.6); CALLS.clear(); typ('kouenn'); time.sleep(1.0)
    for n in range(14):
        if shown() == '公演': break
        key(0x20, 0.6)
    say('PICK', f, shown()); press(*P.margin()); time.sleep(1.2); press(*P.end_of(f)); time.sleep(1.0); press(*P.margin()); time.sleep(0.8)
h = state('end')
for sid, was, now in left:
    say('R', sid, J(dict(was=was, field=now, in_history=h.count(was))))
say('DONE record')
