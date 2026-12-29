"""gray.py WORKDIR: the gray continuation is showing and the person goes
elsewhere (Chrome's three fields, then Notepad). The gray words were never
typed: they must not stay anywhere."""
from r8 import *  # noqa
start(); serve()
other = lib.other_app(); place(other.hw, 1220, 60, 600, 400)
a = lib.notepad(100, 420); place(a.hw, 100, 950, 1000, 120)
P = Page('chrome')
set_live(False)
c = config(); c.use_zenz_live_correction = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)


def show(f):
    clean(P); press(*P.end_of(f)); time.sleep(0.6)
    typ('siryouwookuttekudasai'); time.sleep(1.5); key(0x0D, 1.2); ask('reset'); time.sleep(0.4)
    press(*P.end_of(f)); time.sleep(0.6); CALLS.clear()
    typ('siryou'); time.sleep(1.2); key(0x20, 1.8)
    return val(f)


for n in (1, 2, 3):
    for f in ('i', 't', 'c'):
        for action in ('margin', 'other', 'button', 'address', 'alttab', 'same_click'):
            sid = f'chrome/{f}/gray/{action}#{n}'
            try:
                during = show(f)
                if n == 1 and f == 'i' and action == 'margin': shot(f'gray-{VER}', (0, 0, 700, 300))
                if action == 'margin': press(*P.margin())
                elif action == 'other': press(*P.end_of('o'))
                elif action == 'button': press(*button(P))
                elif action == 'address': press(*P.address())
                elif action == 'alttab': combo('alt', 'tab')
                else: press(*at_char(P, f, 1))
                time.sleep(1.2); left = vals()
                if action == 'alttab': combo('alt', 'tab'); time.sleep(1.2)
                if action == 'address': press(*P.margin()); time.sleep(0.6)
                press(*P.end_of(f)); time.sleep(1.0); back = val(f)
                typ('inu'); time.sleep(1.0); key(0x0D, 0.9)
                say('R', sid, J(dict(during=during, left=left, back=back, final=vals())))
            except Exception as e:
                say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
P.close()
# Notepad: the gray text, then a click inside the same text
lib.hook(a.pid); place(a.hw, 100, 80, 800, 300)
for n in (1, 2, 3):
    a.front(); esc(); a.set(); typ('siryouwookuttekudasai'); time.sleep(1.5); key(0x0D, 1.2); esc(); a.set()
    a.front(); typ('siryou'); time.sleep(1.2); key(0x20, 1.8); during = a.text()
    r = wintypes.RECT(); user32.GetWindowRect(a.edit, ctypes.byref(r))
    press(r.left + 30, r.top + 16); time.sleep(1.2); left = a.text()
    typ('inu'); time.sleep(1.0); key(0x0D, 0.9)
    say('R', f'notepad/n/gray/same_click#{n}', J(dict(during=during, left=left, final=a.text())))
say('DONE gray')
