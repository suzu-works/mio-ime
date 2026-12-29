"""risk.py WORKDIR APP: the mouse is used while something is being typed, on
that very text, on the browser's own parts and on the candidate window.
"""
from r9 import *  # noqa
import shutil
APP = sys.argv[2]
ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else None
REP = int(sys.argv[4]) if len(sys.argv) > 4 else 2
start(); serve()
say('CRASHES before', crashes())


def compose(P, f, word='asitanoyotei'):
    clean(P); ask('set:' + J({f: PRE})); time.sleep(0.2)
    press(*P.end_of(f)); time.sleep(0.6)
    CALLS.clear(); typ(word); time.sleep(1.3)
    if MODE == 'conv': key(0x20, 0.9)
    return shown() or val(f)[len(PRE):]


def end_and_type(P, f, click=True):
    if click: press(*P.end_of(f)); time.sleep(0.8)
    typ('inu'); time.sleep(1.0); key(0x0D, 0.9)
    return val(f)


def one(P, name, f, sid):
    own = lambda n: at_char(P, f, len(PRE) + n)
    if name == 'pick':
        clean(P); ask('set:' + J({f: PRE})); time.sleep(0.2); press(*P.end_of(f)); time.sleep(0.6)
        CALLS.clear(); typ('kouenn'); time.sleep(1.2); key(0x20, 0.7); key(0x20, 1.0)
        first = val(f)[len(PRE):]; w = cands()
        if not w: return say('R', sid, J(dict(ok=False, why='no candidate window', first=first)))
        l, t, r, b = w[0]; m = len(CALLS)
        press(l + (r - l) // 2, t + int((b - t) * 0.3)); time.sleep(1.3)
        picked = val(f)[len(PRE):]; s = submits(m); sent = [c[:50] for c in calls(m) if c.startswith('in ')]
        key(0x0D, 0.9); got = val(f)
        return say('R', sid, J(dict(ok=picked != first and got == PRE + picked, first=first, picked=picked, got=got, submit=s, sent=sent[:4], left=left_windows())))
    if name == 'suggest':
        clean(P); ask('set:' + J({f: PRE})); time.sleep(0.2); press(*P.end_of(f)); time.sleep(0.6)
        CALLS.clear(); typ('arigatou'); time.sleep(1.8)
        first = val(f)[len(PRE):]; w = cands()
        if not w: return say('R', sid, J(dict(ok=None, why='no suggestion window', first=first)))
        l, t, r, b = w[0]; m = len(CALLS)
        press(l + (r - l) // 3, t + 14); time.sleep(1.3)
        got = val(f); key(0x1B, 0.3)
        return say('R', sid, J(dict(ok=got.startswith(PRE) and len(got) > len(PRE), first=first, got=got, final=val(f), sent=[c[:50] for c in calls(m) if c.startswith('in ')][:4], left=left_windows())))
    if name == 'omnibox':
        clean(P); press(*P.address()); time.sleep(0.8)
        CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
        if MODE == 'conv': key(0x20, 0.9)
        before = omnibox(P); m = len(CALLS)
        press(*P.margin()); time.sleep(1.2); left = left_windows(); after = vals()
        press(*P.end_of(f)); time.sleep(0.8); typ('inu'); time.sleep(1.0); key(0x0D, 0.9); got = vals()
        return say('R', sid, J(dict(ok=not after and list(got) == [f] and got[f] in DOG, omnibox=before, after=after, got=got, submit=submits(m), left=left)))
    was = compose(P, f)
    m = len(CALLS); extra = {}
    if name == 'own_click':
        press(*own(2)); time.sleep(1.2)
    elif name == 'own_double':
        press(*own(1)); time.sleep(0.08); press(*own(1)); time.sleep(1.2)
    elif name == 'own_drag':
        move_abs(*own(1)); time.sleep(0.05); mouse(0x0002)
        for k in range(2, 5): time.sleep(0.08); move_abs(*own(k))
        time.sleep(0.08); mouse(0x0004); time.sleep(1.2)
    elif name in ('own_right', 'toolbar'):
        w0 = top_windows()
        if name == 'own_right': button_at(*own(2), 0x0008, 0x0010)
        else:
            r = wintypes.RECT(); user32.GetWindowRect(P.h, ctypes.byref(r)); press(r.right - 32, P.vy - 22)
        time.sleep(1.5)
        extra['menu'] = [c for h, c in top_windows().items() if h not in w0 and not c.startswith('Mozc')]
        if f == 'i' and n_ == 1: shot(f'{name}-{VER}-{APP}-{MODE}', (0, 0, 1200, 700))
    elif name == 'scrollbar':
        ask('tall'); time.sleep(0.5); w = ask()['width']
        press(P.vx + w - 8, P.vy + 600); time.sleep(1.2); extra['scrolled'] = ask()['scroll']
    elif name == 'tabclick':
        press(P.vx + 390, P.vy - 67); time.sleep(1.5); extra['hidden'] = ask()['hidden']; extra['away'] = left_windows()
        press(P.vx + 130, P.vy - 67); time.sleep(1.5)
    after = val(f); left = left_windows(); s = submits(m)
    alive = P.proc.poll() is None
    if name in ('own_right', 'toolbar'): key(0x1B, 0.3); key(0x1B, 0.3); press(*P.margin()); time.sleep(0.5)
    got = end_and_type(P, f, click=name not in ('own_click', 'scrollbar'))
    if name == 'own_click': want = [PRE + was[:2] + d + was[2:] for d in DOG]
    else: want = [PRE + was + d for d in DOG]
    ok = after == PRE + was and got in want
    if name in ('own_right', 'toolbar') and APP != 'electron': ok = ok and bool(extra['menu'])   # electron has none
    if name == 'scrollbar': ok = ok and extra['scrolled'] > 0
    if name == 'tabclick': ok = ok and extra['hidden']
    say('R', sid, J(dict(ok=ok, was=was, after=after, got=got, submit=s, left=left, alive=alive, **extra)))


def omnibox(P):
    from pywinauto import Desktop
    try:
        w = Desktop(backend='uia').window(handle=P.h)
        for e in w.descendants(control_type='Edit'):
            if 'ddress' in e.window_text() or 'アドレス' in e.window_text(): return e.get_value()
    except Exception as ex:
        return 'unread ' + str(ex)[:40]


NAMES = ['own_click', 'own_double', 'own_drag', 'own_right', 'scrollbar', 'pick', 'suggest']
if APP != 'electron': NAMES += ['toolbar', 'tabclick', 'omnibox']
P = None; k = 0
for MODE in ('typing', 'conv', 'live'):
    for name in (ONLY or NAMES):
        if name == 'suggest' and MODE != 'typing': continue
        if P: P.close(); time.sleep(1)
        k += 1
        shutil.rmtree(W / ('profile-' + APP), ignore_errors=True)
        P = Page(APP)
        set_live(MODE == 'live')
        if name == 'tabclick': combo('ctrl', 't'); time.sleep(2); combo('ctrl', 'tab'); time.sleep(1.5)
        for n_ in range(1, REP + 1):
            for f in ('i', 'c', 't'):
                sid = f'{APP}/{f}/{MODE}/{name}#{n_}'
                try: one(P, name, f, sid)
                except Exception as e:
                    say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
say('CRASHES after', crashes())
say('DONE risk')
