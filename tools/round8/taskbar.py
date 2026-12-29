"""taskbar.py WORKDIR: the blue button beside an ordinary taskbar and under one
that hides itself."""
from r8 import *  # noqa
from winput import _send
import shelflib as S
start()
S.ensure()
S.copy('card-a'); S.copy('card-b'); S.away(); time.sleep(3)
user32.WindowFromPoint.restype = wintypes.HWND


def top_at(x, y):
    w = user32.WindowFromPoint(wintypes.POINT(x, y)); w = user32.GetAncestor(w, 2)
    b = ctypes.create_unicode_buffer(128); user32.GetClassNameW(w, b, 128); return b.value


def opens():
    p = S.open_shelf(); r = bool(p); S.away()
    if S.panel(): key(0x1B)
    time.sleep(1); return r


def middle():
    h = S.handle()[1]
    return ((h[0] + h[2]) // 2, (h[1] + h[3]) // 2)


sw, sh = screen_size()
x, y = middle()
say('ORDINARY', J(dict(button=S.handle()[1], top=top_at(x, y), taskbar=S.win('Shell_TrayWnd')[3], opens=opens())))
h = S.handle()[1]
shot(f'ordinary-{VER}', (h[0] - 150, sh - 140, h[2] + 150, sh), full=True)


class APPBARDATA(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('hWnd', wintypes.HWND), ('uCallbackMessage', wintypes.UINT), ('uEdge', wintypes.UINT),
                ('rc', wintypes.RECT), ('lParam', wintypes.LPARAM)]


d = APPBARDATA(); d.cbSize = ctypes.sizeof(d); d.lParam = 1
ctypes.windll.shell32.SHAppBarMessage(10, ctypes.byref(d)); time.sleep(3)
# the button dragged to the bottom edge
x, y = middle()
move_abs(x, y); time.sleep(0.3); mouse(0x0002); time.sleep(0.3)
for k in range(1, 21): move_abs(x + (900 - x) * k / 20, y + (sh - 3 - y) * k / 20); time.sleep(0.03)
mouse(0x0004); time.sleep(1.0); key(0x1B); S.away(); time.sleep(3)
a = lib.notepad(); a.front(); move_abs(400, 300); time.sleep(3)
say('BUTTON at bottom', S.handle()[1], 'state', ctypes.windll.shell32.SHAppBarMessage(4, ctypes.byref(d)))
h = S.handle()[1]; x, y = (h[0] + h[2]) // 2, h[1] + 4
say('HIDDEN', J(dict(point=(x, y), top=top_at(x, y), taskbar=S.win('Shell_TrayWnd')[3])))
shot(f'hidden-{VER}', (h[0] - 150, sh - 90, h[2] + 150, sh), full=True)
for n in range(1, 6):
    a.front(); move_abs(400, 300); time.sleep(3)
    move_abs(300, sh - 1); t0 = time.time(); seen = []
    for t in (0.3, 0.7, 1.2, 2, 3, 5, 8):
        time.sleep(max(0, t0 + t - time.time())); seen.append((t, top_at(x, y)))
    tr = S.win('Shell_TrayWnd')[3]
    stayed = top_at(x, y)
    if n == 1: shot(f'shown-{VER}', (h[0] - 150, sh - 90, h[2] + 150, sh), full=True)
    a.front(); move_abs(400, 300); time.sleep(4)
    back = top_at(x, y)
    if n == 1: shot(f'retracted-{VER}', (h[0] - 150, sh - 90, h[2] + 150, sh), full=True)
    say('AUTOHIDE', n, J(dict(shown=seen, taskbar=tr, retracted_top=back, taskbar_after=S.win('Shell_TrayWnd')[3], button=S.handle()[1], opens=opens())))
say('DONE taskbar')
