"""The same leaving and coming back in Notepad (nothing should differ)."""
from r7 import *  # noqa
lib.start()
a = lib.notepad(); b = lib.other_app()
place(b.hw, 1220, 60, 600, 400)
lib.hook(a.pid)
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live')
    for action in ('alttab', 'otherwin'):
        for n in (1, 2):
            a.front(); esc(); a.set(); CALLS.clear(); typ('asitanoyotei'); time.sleep(1.3)
            if mode == 'conv': key(0x20, 0.9)
            was = shown()
            if action == 'alttab': combo('alt', 'tab')
            else: press(1600, 300)
            time.sleep(1.2)
            away = a.text(); left = len(cands())
            if action == 'alttab': combo('alt', 'tab')
            else: press(400, 300)
            time.sleep(1.3)
            back = a.text(); bw = len(cands())
            typ('neko'); time.sleep(1.0); key(0x0D, 0.9)
            say('R', f'notepad/n/{mode}/{action}#{n}', J(dict(was=was, away=away, windows=left, back=back, back_windows=bw, final=a.text())))
say('DONE notepad')
