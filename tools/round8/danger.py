"""danger.py WORKDIR APP MODE REPEATS: a text is left in a field and the person
comes back, goes to a filled field, leaves the window. "want" is what the
fields must hold if nothing is lost, doubled or put elsewhere."""
from r8 import *  # noqa
from winput import _send
import shutil
APP, MODES, REP = sys.argv[2], sys.argv[3].split(','), int(sys.argv[4])
ONLY = sys.argv[5].split(',') if len(sys.argv) > 5 else None
MODE = MODES[0]
start(); serve()
other = lib.other_app()
place(other.hw, 1220, 60, 600, 400)
P = None
PRE = '前から書いた文章です'
DOG = ('いぬ', '犬', 'イヌ', '戌', '狗', '居ぬ', '往ぬ')
CAT = ('ねこ', '猫', 'ネコ')


def type_left(f, pos=None, pre=''):
    clean(P)
    if pre: ask('set:' + J({f: pre})); time.sleep(0.2)
    press(*(P.end_of(f) if pos is None else at_char(P, f, pos))); time.sleep(0.6)
    CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
    if MODE == 'conv': key(0x20, 0.9)
    v = val(f)
    at = len(pre) if pos is None else pos
    return v[at:len(v) - (len(pre) - at)], v       # the text being typed, the field


def type_after(word='inu'):
    time.sleep(0.7); typ(word); time.sleep(1.0); key(0x0D, 0.9)


def report(sid, ok, **kw):
    say('R', sid, J(dict(ok=ok, **kw)))


def one(name, f, n):
    sid = f'{APP}/{f}/{MODE}/{name}#{n}'
    g = 'o'
    if name in ('back_end', 'back_mid', 'send'):
        was, during = type_left(f); m = len(CALLS)
        if name == 'send':
            ask('clears:' + f); press(*button(P))
        else: press(*P.margin())
        time.sleep(1.2); s1 = submits(m); after = val(f)
        press(*(at_char(P, f, 2) if name == 'back_mid' else P.end_of(f))); type_after()
        got = val(f)
        if name == 'send': want = list(DOG)
        elif name == 'back_end': want = [was + d for d in DOG]
        else: want = [was[:2] + d + was[2:] for d in DOG]
        report(sid, got in want and not [k for k in vals() if k != f], was=was, after_click=after, got=got, fields=vals(), submit_at_click=s1, submit_all=submits(m))
    elif name in ('pre_end', 'pre_mid'):
        was, during = type_left(f, None if name == 'pre_end' else 5, PRE); m = len(CALLS)
        press(*P.margin()); time.sleep(1.2); after = val(f)
        press(*(at_char(P, f, 3) if name == 'pre_end' else P.end_of(f))); type_after()
        got = val(f)
        if name == 'pre_end': want = [PRE[:3] + d + PRE[3:] + was for d in DOG]
        else: want = [PRE[:5] + was + PRE[5:] + d for d in DOG]
        report(sid, got in want, was=was, after_click=after, got=got, submit_all=submits(m))
    elif name == 'same_click':
        was, during = type_left(f, None, PRE); m = len(CALLS)
        press(*at_char(P, f, 3)); time.sleep(1.2); after = val(f); type_after()
        got = val(f)
        report(sid, got in [PRE[:3] + d + PRE[3:] + was for d in DOG], was=was, after_click=after, got=got, submit_all=submits(m))
    elif name in ('o_margin', 'o_direct', 'o_button'):
        clean(P); ask('set:' + J({g: '先にあった文'})); time.sleep(0.2)
        press(*P.end_of(f)); time.sleep(0.6)
        CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
        if MODE == 'conv': key(0x20, 0.9)
        was = val(f); m = len(CALLS)
        if name == 'o_margin': press(*P.margin()); time.sleep(1.2)
        if name == 'o_button': press(*button(P)); time.sleep(1.2)
        press(*(at_char(P, g, 3) if name == 'o_direct' else P.end_of(g))); type_after('neko')
        go, gf = val(g), val(f)
        if name == 'o_direct': want = ['先にあ' + c + 'った文' for c in CAT]
        else: want = ['先にあった文' + c for c in CAT]
        report(sid, go in want and gf == was, was=was, field=gf, other=go, submit_all=submits(m))
    elif name == 'pw_direct':
        clean(P); press(*P.end_of(f)); time.sleep(0.6)
        CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
        if MODE == 'conv': key(0x20, 0.9)
        was = val(f); m = len(CALLS)
        press(*P.end_of('pw')); type_after('neko')
        go, gf = val('pw'), val(f)
        report(sid, go == 'neko' and gf == was, was=was, field=gf, other=go, fields=vals(), submit_all=submits(m))
    elif name in ('alttab', 'otherwin', 'newtab'):
        was, during = type_left(f); m = len(CALLS)
        press(*P.margin()); time.sleep(1.2)
        other.set()
        if name == 'alttab': combo('alt', 'tab')
        elif name == 'otherwin': press(1600, 300)
        else: combo('ctrl', 't')
        time.sleep(1.5); away_text = other.text(); away_windows = len(cands())
        if name == 'alttab': combo('alt', 'tab')
        elif name == 'otherwin': press(*P.margin())
        else: combo('ctrl', 'w')
        time.sleep(1.5); back = val(f); bw = len(cands())
        press(*P.end_of(f)); type_after('neko')
        got = val(f)
        report(sid, back == was and got in [was + c for c in CAT] and not away_text and [k for k in vals()] == [f],
               was=was, back=back, got=got, fields=vals(), away=away_text, windows=[away_windows, bw], submit_all=submits(m))
    elif name.startswith('first_'):
        # back in the field, the first key is not one that writes kana
        if name == 'first_paste': ps("Set-Clipboard -Value 'ZZ'"); time.sleep(0.5)
        was, during = type_left(f); m = len(CALLS)
        press(*P.margin()); time.sleep(1.2); press(*P.end_of(f)); time.sleep(0.9)
        before_keys = len(ask()['log'])
        if name == 'first_bs':
            key(0x08, 0.9); step = val(f); want_step = [was[:-1]]; type_after(); want = [was[:-1] + d for d in DOG]
        elif name == 'first_enter':
            key(0x0D, 0.9); step = ask()['values'][f]; want_step = [was + '\n', was + '\n\n'] if f != 'i' else [was]; type_after(); want = [was + d for d in DOG]
        elif name == 'first_left':
            key(0x25, 0.3); key(0x25, 0.5); step = val(f); want_step = [was]; type_after(); want = [was[:-2] + d + was[-2:] for d in DOG]
        elif name == 'first_paste':
            combo('ctrl', 'v'); time.sleep(0.9); step = val(f); want_step = [was + 'ZZ']; type_after(); want = [was + 'ZZ' + d for d in DOG]
        else:
            key(0x19, 0.8); typ('abc'); time.sleep(0.9); step = val(f); want_step = [was + 'abc']; key(0x19, 0.8); type_after(); want = [was + 'abc' + d for d in DOG]
        keys = [e[1] for e in ask()['log'][before_keys:] if e[0] == 'keydown']
        got = val(f)
        report(sid, step in want_step and got in want, was=was, step=step, got=got, keys=keys[:4], submit_all=submits(m))
    elif name in ('cand', 'cand0'):
        if name == 'cand':
            was, during = type_left(f); press(*P.margin()); time.sleep(1.2)
        else:
            clean(P); was = '明日の予定'; ask('set:' + J({f: was})); time.sleep(0.2)
        press(*P.end_of(f)); time.sleep(0.8)
        typ('a'); time.sleep(0.8); first = [w for w in cands()]
        key(0x20, 0.7); key(0x20, 1.0); w = cands()
        caret = at_char(P, f, len(was))
        if n == 1 and f == 'i': shot(f'cand-{VER}-{APP}-{MODE}-{name}', (0, 0, 700, 500))
        report(sid, bool(w), typed_window=first, window=w, caret=caret,
               offset=[w[0][0] - caret[0], w[0][1] - caret[1]] if w else None)
        key(0x0D, 0.5)


NAMES = ['back_end', 'back_mid', 'pre_end', 'pre_mid', 'send', 'same_click', 'o_margin', 'o_direct', 'o_button',
         'alttab', 'otherwin', 'cand', 'cand0',
         'first_bs', 'first_enter', 'first_left', 'first_paste', 'first_abc', 'pw_direct'] + ([] if APP == 'electron' else ['newtab'])
# After some of these a browser starts to end compositions by itself (seen in
# the released build), which hides what is being tested: every scenario gets a
# browser of its own.
for MODE in MODES:
    for name in (ONLY or NAMES):
        if P: P.close(); time.sleep(1); shutil.rmtree(W / ('profile-' + APP), ignore_errors=True)
        P = Page(APP)
        set_live(MODE == 'live'); say('LIVE', config().use_live_conversion)
        for n in range(1, REP + 1):
            for f in ('i', 'c', 't'):
                try: one(name, f, n)
                except Exception as e:
                    say('R', f'{APP}/{f}/{MODE}/{name}#{n}', J(dict(error=repr(e)))); time.sleep(1)
say('DONE danger')
