"""mix.py WORKDIR APP MODE: typed (converted, live converted), a click on the
margin or the button, then 猫 in another field. Ten of each per field."""
from r8 import *  # noqa
APP, MODE = sys.argv[2], sys.argv[3]
start(); serve()
P = Page(APP)
set_live(MODE == 'live'); say('LIVE', config().use_live_conversion)
for n in range(1, 11):
    for f in ('i', 't', 'c'):
        for action in ('margin', 'button'):
            sid = f'{APP}/{f}/{MODE}/{action}#{n}'
            try:
                clean(P); press(*P.end_of(f)); time.sleep(0.6)
                CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
                if MODE == 'conv': key(0x20, 0.9)
                was = val(f); m = len(CALLS)
                press(*(P.margin() if action == 'margin' else button(P))); time.sleep(1.2)
                after = vals(); left = len(cands()); s1 = submits(m)
                press(*P.end_of('o')); time.sleep(0.7); typ('neko'); time.sleep(1.0); key(0x0D, 0.9)
                v = vals()
                say('R', sid, J(dict(was=was, after=after.get(f, ''), o=v.get('o', ''), f=v.get(f, ''), windows=left,
                                     submit_at_click=s1, submit_all=submits(m))))
            except Exception as e:
                say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
say('DONE mix')
