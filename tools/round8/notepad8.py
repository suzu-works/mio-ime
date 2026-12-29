"""notepad8.py WORKDIR: in Notepad, a click elsewhere in the same text while
something is being typed (the application ends the composition itself)."""
from r8 import *  # noqa
start()
a = lib.notepad()
lib.hook(a.pid)
PRE = '前から書いた文章です'
for mode in ('typing', 'conv', 'live'):
    set_live(mode == 'live')
    for where, dx, dy in (('inside', 40, 16), ('below', 300, 150)):
        for n in (1, 2, 3):
            a.front(); esc(); a.set(PRE); combo('ctrl', 'end'); time.sleep(0.3); CALLS.clear()
            typ('asitanoyotei'); time.sleep(1.3)
            if mode == 'conv': key(0x20, 0.9)
            during = a.text()
            r = wintypes.RECT(); user32.GetWindowRect(a.edit, ctypes.byref(r))
            press(r.left + dx, r.top + dy); time.sleep(1.3); left = a.text(); w = len(cands())
            typ('inu'); time.sleep(1.0); key(0x0D, 0.9)
            say('R', f'notepad/{where}/{mode}#{n}', J(dict(during=during, left=left, final=a.text(), windows=w, submits=submits(0))))
say('DONE notepad8')
