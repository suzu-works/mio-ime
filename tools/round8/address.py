"""address.py WORKDIR APP: the address bar is clicked while something is being
typed, and the field is clicked again. Also with text already in the field."""
from r8 import *  # noqa
APP = sys.argv[2]
start(); serve()
P = Page(APP)
PRE = '前から書いた文章です'
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live'); say('LIVE', config().use_live_conversion)
    for n in (1, 2, 3):
        for f in ('i', 't', 'c'):
            for pre in ('', PRE):
                sid = f'{APP}/{f}/{mode}/{"filled" if pre else "empty"}#{n}'
                try:
                    clean(P)
                    if pre: ask('set:' + J({f: pre})); time.sleep(0.2)
                    press(*P.end_of(f)); time.sleep(0.6)
                    CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
                    if mode == 'conv': key(0x20, 0.9)
                    was = val(f)[len(pre):]; m = len(CALLS)
                    press(*P.address()); time.sleep(1.5); after = val(f); left = len(cands())
                    if n == 1 and f == 'i' and not pre: shot(f'address-{VER}-{APP}-{mode}', (0, 0, 1200, 300))
                    press(*P.margin()); time.sleep(0.6); closed = val(f); press(*P.end_of(f)); time.sleep(1.2); back = val(f)
                    typ('inu'); time.sleep(1.0); key(0x0D, 0.9); got = val(f)
                    say('R', sid, J(dict(was=was, after=after, back=back, got=got, windows=left, submit_all=submits(m),
                                         kept=got.count(was), lost=was not in got, double=got.count(was) > 1,
                                         ok=got in [pre + was + d for d in ('いぬ', '犬', 'イヌ')])))
                except Exception as e:
                    say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
say('DONE address')
