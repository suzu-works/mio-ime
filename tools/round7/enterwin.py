"""Settings saved, then a word committed with Enter: is there a window of next
words? (The next version never shows it.)"""
from r7 import *  # noqa
from pywinauto import Desktop
APP = sys.argv[2]
lib.start()
serve()
P = Page(APP)


def dialog_save(n):
    """The real settings window: 保存して閉じる."""
    subprocess.Popen([str(lib.DIR / 'mozc_tool.exe'), '--mode=config_dialog']); time.sleep(7)
    for w in Desktop(backend='uia').windows():
        if 'mio の設定' in w.window_text():
            names = {c.window_text(): c for c in w.descendants(control_type='Button')}
            c = names.get('保存して閉じる')
            r = c.rectangle(); click((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(3)
            say('dialog saved', n, 'button enabled', c is not None)
            return
    say('dialog NOT FOUND', n)


def begin():
    focus(P.h); key(0x1B, 0.05); press(*P.margin()); time.sleep(0.15); ask('reset'); time.sleep(0.45)
    press(*P.end_of('i')); time.sleep(0.6); key(0x1B, 0.1); CALLS.clear()


def word(keys):
    typ(keys); time.sleep(1.0); key(0x0D, 1.3)


def check(tag, n):
    begin(); word('kyouha')
    offered = []
    for d, x, _ in CALLS:
        if d == 'out' and '"result"' in x: offered = json.loads(x).get('cands', [])
    say('ENTER', f'{APP}/{tag}#{n}', J(dict(windows=len(cands()), offered=offered, value=ask()['values']['i'])))
    if n == 1: shot(f'enter-{VER}-{APP}-{tag}', (0, 0, 1200, 500))
    key(0x1B, 0.3)


begin()
for _ in range(4): word('kyouha'); word('iitenkidesu')
for n in (1, 2, 3): check('as-started', n)
for n in (1, 2, 3):
    dialog_save(n); check('after-dialog-save', n)
for n in (1, 2, 3):
    lib.save_settings(); check('after-ipc-save', n)
say('DONE enterwin')
