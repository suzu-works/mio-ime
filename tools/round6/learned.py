"""Items 5 and 7: teach the three kinds of learning, forget them with the
buttons of the settings window (no restart), and look again."""
from lib import *  # noqa
import lib
from pywinauto import Desktop

start()
c = config(); c.use_live_conversion = False; c.use_zenz_live_correction = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)
say('CONFIG live', config().use_live_conversion, 'zenz', config().use_zenz_live_correction)
a = lib.notepad()
b = lib.other_app()
lib.hook(a.pid); lib.hook(b.pid)


def shown():
    """The preedit the application was last told to show (a composition is not
    in what WM_GETTEXT returns)."""
    for d, n, x in reversed(CALLS):
        if d == 'out' and ('"pre"' in n or '"result"' in n):
            o = json.loads(n)
            return o.get('pre', '')
    return ''
NAMES3 = [('アプリごとの選び方', ['app_conversion_memory.tsv']),
          ('打ち間違いの直し方', ['typo_learned.tsv', 'typo_fix_rejected.tsv']),
          ('数字の書き方', ['number_style_learned.tsv'])]


def files():
    return {f.name: f.stat().st_size for f in sorted(PROFILE.iterdir()) if f.is_file() and f.suffix not in ('.lock', '.ipc')}


def content(name):
    f = PROFILE / name
    if not f.exists(): return None
    return [l.split('\t')[:4] for l in f.read_text('utf-8', 'replace').splitlines() if l and not l.startswith('#')]


def show(tag):
    for _, fs in NAMES3:
        for n in fs: say('FILE', tag, n, J(content(n)))


def pick(app, keys, word, tag, force=False):
    """Types, presses Space until `word` is shown, Enter."""
    app.front(); esc(); app.set(); CALLS.clear(); letters(keys); time.sleep(1.3)
    seen = [shown()]
    for n in range(14):
        if shown() == word and (n or not force): break
        tap('space'); time.sleep(0.7); seen.append(shown())
    ok = shown() == word
    tap('enter'); time.sleep(0.8)
    say('PICK', tag, keys, word, 'ok' if ok else 'NOT FOUND', J(seen[-6:]) if not ok else len(seen) - 1)
    esc(); app.set(); time.sleep(0.3)
    return ok


def look(app, keys, tag, spaces=2):
    """What is shown while typing and after each Space; nothing is committed."""
    app.front(); esc(); app.set(); CALLS.clear(); letters(keys); time.sleep(1.4)
    seen = [shown()]
    for _ in range(spaces): tap('space'); time.sleep(0.9); seen.append(shown())
    esc(); app.set(); time.sleep(0.3)
    say('LOOK', tag, keys, J(seen))
    return seen


def fix_look(tag):
    a.front(); esc(); a.set(); CALLS.clear(); letters('arigatougosaimasu'); time.sleep(1.5); t = shown(); esc(); a.set()
    say('LOOK', tag, 'arigatougosaimasu', J(t))
    return t


def teach():
    for i in range(3): pick(b, 'kouenn', '公演', 'B')
    for i in range(3): pick(a, 'kouenn', '講演', 'A')
    for i in range(3): pick(a, '3', '3', 'A', True)
    for i in range(3): pick(b, '3', '３', 'B', True)
    # the automatic correction taken back
    fix_look('fix-before-reject')
    a.front(); a.set(); CALLS.clear(); letters('arigatougosaimasu'); time.sleep(1.5); seen = [shown()]; tap('back'); time.sleep(1.0); seen.append(shown()); esc(); a.set()
    say('REJECT arigatou', J(seen))
    # a slip typed, taken back, then the word
    a.front()
    for i in range(2):
        letters('kousrei'); time.sleep(1.0); esc(); a.set(); time.sleep(0.3)
        pick(a, 'kousei', '更生', 'A slip')
    time.sleep(32)
    pick(b, 'kouenn', '公演', 'B flush')          # writes what waited for 30 seconds
    pick(b, '3', '３', 'B flush number', True)
    letters('kousrei'); time.sleep(1.0); esc(); a.set()
    pick(a, 'kousei', '更生', 'A slip again')


def looks(tag):
    r = dict(app_a=look(a, 'kouenn', tag + ' A'), app_b=look(b, 'kouenn', tag + ' B'),
             num_a=look(a, '3', tag + ' A', 1), num_b=look(b, '3', tag + ' B', 1),
             slip=look(a, 'kousrei', tag, 1), fix=fix_look(tag))
    return r


def window(words, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        for w in Desktop(backend='uia').windows():
            try:
                if any(x in w.window_text() for x in words): return w
            except Exception:
                pass
        time.sleep(0.5)


def control(w, name, kind=None):
    for c in w.descendants():
        try:
            if c.window_text() == name and (kind is None or c.element_info.control_type == kind): return c
        except Exception:
            pass


def press(c, wait=1.5):
    r = c.rectangle(); click((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(wait)


def settings():
    set_scale(150); time.sleep(4); say('screen', screen_size(), get_scale()['now'])
    subprocess.Popen([str(lib.DIR / 'mozc_tool.exe'), '--mode=config_dialog']); time.sleep(7)
    w = window(['mio の設定']); time.sleep(1)
    place(w.handle, 40, 0, 1100, 1030); time.sleep(2)
    press(control(w, '学習と履歴', 'CheckBox'))
    return w


def scroll_down(w):
    r = w.rectangle(); mouse_move((r.left + r.right) // 2 + 100, (r.top + r.bottom) // 2); time.sleep(0.3)
    for _ in range(40): wheel(1); time.sleep(0.05)
    time.sleep(1.5)


def card_picture(w):
    """The card with the buttons that delete."""
    r = w.rectangle(); say('window', (r.left, r.top, r.right, r.bottom))
    scroll_down(w)
    buttons = []
    for c in w.descendants(control_type='Button'):
        t = c.window_text()
        if t.endswith('消す') or '出さない' in t or t.endswith('…'):
            q = c.rectangle(); buttons.append((t, q.left, q.top, q.right, q.bottom))
    hr = control(w, '覚えた内容を消す', 'Text').rectangle()
    say('CARD header', (hr.left, hr.top, hr.right, hr.bottom), 'window', (r.left, r.top, r.right, r.bottom), 'screen', screen_size())
    say('CARD buttons', J([b for b in buttons]))
    shot(f'card-{VER}', full=True)


def close(w):
    c = control(w, 'キャンセル', 'Button')
    if c is not None: press(c, 2)
    if window(['mio の設定'], 2): w.close(); time.sleep(2)
    set_scale(100); time.sleep(3)


def forget(w, name, answer):
    btn = control(w, f'{name}を消す', 'Button')
    if btn is None: say('BUTTON', name, 'NOT FOUND'); return False
    try: btn.iface_scroll_item.ScrollIntoView(); time.sleep(0.8)
    except Exception as e: say('scroll', e)
    scroll_down(w); q = btn.rectangle(); r = w.rectangle()
    if q.bottom > min(r.bottom, screen_size()[1]) - 60: say('BUTTON', name, 'NOT ON SCREEN', (q.top, q.bottom)); shot('offscreen', full=True); return False
    press(btn, 2)
    box_button = None
    for x in Desktop(backend='uia').windows():
        for scope in (x,):
            c = control(scope, answer, 'Button')
            if c is not None: box_button = c; break
        if box_button: break
    say('CONFIRM', name, answer, 'shown' if box_button else 'MISSING')
    if box_button is None: say('CONFIRM', name, answer, 'NOT FOUND'); shot(f'confirm-missing', full=True); tap('esc'); return False
    if name == NAMES3[0][0] and answer == 'やめる': shot(f'confirm-{VER}', full=True)
    press(box_button, 2.5)
    return True


if VER == 'old':
    teach(); show('taught'); looks('taught')
    say('FILES all', J(files()))
    w = settings()
    for name, _ in NAMES3: say('BUTTON', name, 'present' if control(w, f'{name}を消す', 'Button') else 'absent')
    card_picture(w); close(w)
    say('DONE learned')
    sys.exit()

look(a, 'kouenn', 'fresh A'); look(a, 'kousrei', 'fresh', 1); fix_look('fresh')
teach()
show('taught')
taught = looks('taught')
fix_look('taught-fix')
say('FILES all', J(files()))
w = settings()
card_picture(w)
for name, fs in NAMES3:
    before = files()
    forget(w, name, 'やめる')
    say('NO', name, 'kept', all((PROFILE / f).exists() for f in fs if f in before), 'changed', J({k: (before.get(k), v) for k, v in files().items() if before.get(k) != v}))
    before = files(); had = [f for f in fs if f in before]
    forget(w, name, '消す')
    after = files()
    say('YES', name, 'had', had, 'left', [f for f in fs if f in after], 'other files gone', sorted(set(before) - set(after) - set(fs)))
close(w)
show('deleted')
say('mio processes', ps(f"Get-Process | ? {{ $_.Path -like '{lib.DIR}*' }} | % {{ $_.Name + ' ' + $_.Id + ' ' + $_.StartTime.ToString('T') }}"))
looks('forgotten')
show('after-looking')
# more use, past the 30 seconds between writes: the old rows must not come back
for i in range(3): pick(a, 'kisha', '記者', 'A after')
pick(a, '5', '５', 'A after')
letters('asitta'); time.sleep(1.0); esc(); a.set()
pick(a, 'asita', '明日', 'A after slip')
time.sleep(32)
pick(a, 'kisha', '記者', 'A after flush')
pick(a, '5', '５', 'A after flush')
pick(b, 'kisha', '汽車', 'B after flush')
show('used-again')
say('FILES all', J(files()))
say('mio processes', ps(f"Get-Process | ? {{ $_.Path -like '{lib.DIR}*' }} | % {{ $_.Name + ' ' + $_.Id + ' ' + $_.StartTime.ToString('T') }}"))
# the usual choice of an application, seen by itself: one row put in the file
# for a word not typed in this run, so that no other memory can explain it
look(a, 'kikann', 'seed-before', 1)
rows = (PROFILE / 'app_conversion_memory.tsv').read_text('utf-8') if (PROFILE / 'app_conversion_memory.tsv').exists() else ''
(PROFILE / 'app_conversion_memory.tsv').write_text(rows + f'notepad.exe\tきかん\t帰還\t4\t{int(time.time())}\n', 'utf-8', newline='\n')
time.sleep(62)
look(a, 'kikann', 'seed-loaded A', 1); look(b, 'kikann', 'seed-loaded B', 1)
w = settings(); card_picture(w)
before = files(); forget(w, NAMES3[0][0], '消す'); say('SEED files left', [f for f in NAMES3[0][1] if f in files()]); close(w)
look(a, 'kikann', 'seed-forgotten A', 1)
say('DONE learned')
