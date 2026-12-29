"""The copy shelf, used with the mouse: where its cards are is computed from
the window's size (100% scale: header 36, search box 34, a card 52 + 4)."""
from r7 import *  # noqa
from winput import _send
import lib

SHIFT, CTRL = 0xA0, 0xA2


def win(cls):
    for w in windows():
        if w[2] == cls: return w


def panel(): return win('SakiyomiCopyShelfPanel')
def handle():
    for h, title, cls, r in all_windows():
        if cls == 'SakiyomiCopyShelfHandle': return h, r


def all_windows():
    out = []

    def cb(h, _):
        c = ctypes.create_unicode_buffer(128); user32.GetClassNameW(h, c, 128)
        r = wintypes.RECT(); user32.GetWindowRect(h, ctypes.byref(r))
        out.append((h, '', c.value, (r.left, r.top, r.right, r.bottom))); return True
    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def procs():
    return ps("Get-CimInstance Win32_Process -Filter \"Name like '%broker%'\" | % { '' + $_.ProcessId + ' ' + $_.CommandLine }")


def ensure():
    if handle() is None or win('SakiyomiCopyShelfHandle') is None:
        subprocess.Popen([lib.BROKER, '--mode=copy_shelf']); time.sleep(4)


def stop():
    k = ctypes.WinDLL('kernel32'); k.OpenEventW.restype = wintypes.HANDLE
    e = k.OpenEventW(2, False, 'Local\\SakiyomiCopyShelfQuit')
    if e: k.SetEvent(wintypes.HANDLE(e)); k.CloseHandle(wintypes.HANDLE(e))
    time.sleep(4)
    say('shelf stopped', bool(e), 'left', handle() is not None)


def away(): move_abs(500, 700); time.sleep(0.8)


def open_shelf():
    """The mouse on the blue button."""
    ensure()
    for _ in range(3):
        move_abs(500, 700); time.sleep(0.4)
        h = handle()
        l, t, r, b = h[1]
        move_abs((l + r) // 2, (t + b) // 2); time.sleep(1.5)
        if panel():
            p = panel()[3]
            move_abs(p[0] + 100, p[1] + 26); time.sleep(0.6)     # stay on its header
            return p
    say('shelf did not open', handle())


def rect():
    p = panel()
    return p[3] if p else open_shelf()


def body_top(n, bar=False):
    l, t, r, b = rect()
    return (b - t) - 8 - (44 if bar else 0) - (n * 56 - 4)


def point(slot, n, what, bar=False):
    l, t, r, b = rect(); w = r - l
    y = t + body_top(n, bar) + slot * 56
    x = {'grip': 8 + 2 + 11, 'text': 60, 'pin': w - 8 - 4 - 13, 'check': w - 8 - 4 - 26 - 11}[what]
    return (l + x, y + 26)


def click_at(xy):
    move_abs(*xy); time.sleep(0.15); mouse(0x0002); time.sleep(0.06); mouse(0x0004); time.sleep(0.5)


def copy(text):
    ps(f"Set-Clipboard -Value '{text}'"); time.sleep(1.0)


def clip():
    return ps('Get-Clipboard -Raw').strip()


def cards(n):
    """What a click on the grip of each of the n places copies."""
    out = []
    for slot in range(n):
        ps("Set-Clipboard -Value $null"); time.sleep(0.3)
        ensure()
        if not panel(): open_shelf()
        click_at(point(slot, n, 'grip')); time.sleep(0.6)
        out.append(clip())
    return out


def pin(slot, n=1):
    click_at(point(slot, n, 'pin')); time.sleep(1.0)


def pins_file():
    f = PROFILE / 'copy_shelf_pins.txt'
    return f.read_text('utf-8', 'replace').splitlines() if f.exists() else None


def shot_shelf(name):
    p = panel()
    if p: shot(f'{name}-{VER}', p[3])
    else: say('no panel for picture', name)


def edit_boxes():
    out = []
    p = panel()
    if not p: return out

    def cb(c, _):
        n = ctypes.create_unicode_buffer(64); user32.GetClassNameW(c, n, 64)
        if n.value.lower() == 'edit' and user32.IsWindowVisible(c):
            b = ctypes.create_unicode_buffer(2000); user32.SendMessageW(c, 0x000D, 2000, b); out.append((c, b.value))
        return True
    user32.EnumChildWindows(p[0], EnumWindowsProc(cb), 0)
    return out
