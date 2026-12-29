"""click.py WORKDIR APP: while something is being typed, one click elsewhere in
the page. Does the click take: the focus goes there, the button is pressed."""
from r9 import *  # noqa
import shutil
APP = sys.argv[2]
start(); serve()
say('CRASHES before', crashes())
P = None
T = {'iframe': 'fr', 'other': 'o', 'button': 'button', 'pw': 'pw'}
for mode in ('typing', 'conv', 'live'):
    if P: P.close(); time.sleep(1)
    shutil.rmtree(W / ('profile-' + APP), ignore_errors=True)
    P = Page(APP)
    set_live(mode == 'live')
    for n in range(1, 16):
        for name, want in T.items():
            sid = f'{APP}/i/{mode}/{name}#{n}'
            try:
                clean(P); press(*P.end_of('i')); time.sleep(0.6)
                CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
                if mode == 'conv': key(0x20, 0.9)
                m = len(CALLS); d0 = ask()['downs']
                if name == 'button': press(*button(P))
                else: press(*P.end_of(want))
                time.sleep(1.2)
                s = ask(); v = vals()
                say('R', sid, J(dict(ok=s['active'] == want and v == {'i': v.get('i', '')} and bool(v.get('i')), active=s['active'], vals=v,
                                     down=s['downs'] != d0, submit=submits(m), left=left_windows())))
            except Exception as e:
                say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
say('CRASHES after', crashes())
say('DONE click')
