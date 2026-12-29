"""leave.py WORKDIR APP: something is being typed (or converted, or live
converted) and the person goes elsewhere. What stays on the screen, where the
text is, and whether it gets into what is typed afterwards."""
from r7 import *  # noqa
APP = sys.argv[2]
lib.start()
serve()
other = lib.other_app()
place(other.hw, 1220, 60, 600, 400)
P = Page(APP)


def nonempty(v): return {k: x for k, x in v.items() if x}


def front_title():
    h = user32.GetForegroundWindow()
    return next((w[1] for w in windows() if w[0] == h), '')


def omnibox():
    from pywinauto import Desktop
    try:
        w = Desktop(backend='uia').window(handle=P.h)
        for e in w.descendants(control_type='Edit'):
            if 'ddress' in e.window_text() or 'アドレス' in e.window_text(): return e.get_value()
    except Exception as ex:
        return 'unread ' + str(ex)[:40]


def trial(f, mode, action, n):
    sid = f'{APP}/{f}/{mode}/{action}#{n}'
    try:
        focus(P.h)
        for _ in range(2): key(0x1B, 0.05)
        press(*P.margin()); time.sleep(0.15)
        for _ in range(2): key(0x1B, 0.05)
        ask('reset'); other.set(); time.sleep(0.45)
        press(*P.end_of(f)); time.sleep(0.6)
        CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
        if mode == 'conv': key(0x20, 0.9)
        was = shown(); before = ask()['values']
        m = len(CALLS)
        target = {'other': 'o', 'pw': 'pw', 'search': 's', 'iframe': 'fr', 'button': 'button'}.get(action)
        if action == 'margin': press(*P.margin())
        elif target == 'button': press(*P.at(P.R['button'][0] + 100, P.R['button'][1] + 18))
        elif target: press(*P.end_of(target))
        elif action == 'address': press(*P.address())
        elif action == 'tab': key(0x09)
        elif action == 'alttab': combo('alt', 'tab')
        elif action == 'otherwin': press(1600, 300)
        time.sleep(1.2)
        s = ask(); left = len(cands())
        r = dict(was=was, during=before[f], after=nonempty(s['values']), active=s['active'], windows=left, outs=[c[4:160] for c in calls(m) if c.startswith('out ')][-2:],
                 sent=[c for c in calls(m) if c.startswith('in ')][:6])
        if left and n == 1: shot(f'left-{VER}-{APP}-{f}-{mode}-{action}', (0, 0, 1200, 900))
        if action == 'address':
            r['omnibox'] = omnibox()
            if f == 'i': shot(f'address-{VER}-{APP}-{mode}', (0, 0, 1200, 300))
        if action in ('alttab', 'otherwin'):
            r['other_app'] = other.text(); r['away_front'] = front_title()
            if action == 'alttab': combo('alt', 'tab')
            else: press(*P.end_of(f))
            time.sleep(1.3)
            s = ask(); r['back'] = nonempty(s['values']); r['back_windows'] = len(cands())
            typ('neko'); time.sleep(1.0); key(0x0D, 0.9)
            r['final'] = nonempty(ask()['values'])
        else:
            # type in another field, then back in the first one
            o2 = 's' if action == 'other' else 'o'
            press(*P.end_of(o2)); time.sleep(0.7); typ('neko'); time.sleep(1.0); key(0x0D, 0.9)
            r['second'] = nonempty(ask()['values']); r['second_field'] = o2
            press(*P.end_of(f)); time.sleep(0.7); typ('inu'); time.sleep(1.0); key(0x0D, 0.9)
            r['final'] = nonempty(ask()['values']); r['end_windows'] = len(cands())
        say('R', sid, J(r))
    except Exception as e:
        say('R', sid, J(dict(error=repr(e))))
        focus(P.h); time.sleep(1)


MAIN = ['margin', 'other', 'button'] + ([] if APP == 'electron' else ['address'])
MORE = ['pw', 'search', 'iframe', 'tab', 'alttab', 'otherwin']
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live'); say('LIVE', config().use_live_conversion)
    for f in ('i', 't', 'c'):
        for a in MAIN:
            for n in ((1, 2) if a == 'margin' else (1,)):
                if APP != 'electron' or f != 'c' or a == 'margin': trial(f, mode, a, n)
    for f in (('i', 't') if APP != 'electron' else ('i',)):
        for a in MORE: trial(f, mode, a, 1)
say('DONE leave')
