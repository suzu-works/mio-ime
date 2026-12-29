"""The copy shelf: six cards with the oldest being edited, まとめて貼る with
Shift held, pinned cards over a restart (and over an unreadable file), the blue
button, a taskbar that hides itself."""
from r7 import *  # noqa
from winput import _send
import shelflib as S
lib.start()
c = config(); c.run_with_you_copy_shelf_seconds = 0
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(2)
a = lib.notepad(100, 80)
S.ensure()
say('procs', S.procs()); say('handle', S.handle(), 'screen', screen_size())


def fill():
    """Six new cards c1..c6, c6 the newest."""
    for k in range(1, 7): S.copy(f'card{k}-{fill.n}')
    fill.n += 1


fill.n = 1
# a copy from Notepad is a card like any other
a.front(); a.set('from-notepad'); user32.SendMessageW(a.edit, 0x00B1, 0, -1); combo('ctrl', 'c'); time.sleep(1.2)
S.away(); S.open_shelf(); say('NOTEPAD-COPY', J(S.cards(1))); S.shot_shelf('shelf-one')
# the blue button, at rest
S.away(); time.sleep(3)
h = S.handle()[1]; say('BUTTON rect', h)
shot(f'button-{VER}', (h[0] - 30, h[1] - 20, h[2] + 2, h[3] + 20), full=True)

# editing the oldest of six cards, Ctrl+C / Ctrl+X in the box
for keys in ('c', 'x'):
    for n in (1, 2, 3):
        fill(); want = [f'card{k}-{fill.n - 1}' for k in range(6, 0, -1)]
        S.away(); S.open_shelf()
        S.click_at(S.point(5, 6, 'text')); time.sleep(1.0)
        boxes = S.edit_boxes(); in_box = [t for _, t in boxes if t]
        key(0x24, 0.2); _send(S.SHIFT)
        for _ in range(3): key(0x27, 0.05)
        _send(S.SHIFT, True); time.sleep(0.2)
        _send(S.CTRL); time.sleep(0.05); key(0x43 if keys == 'c' else 0x58); time.sleep(0.05); _send(S.CTRL, True); time.sleep(1.5)
        copied = S.clip(); box2 = [t for _, t in S.edit_boxes() if t]
        if n == 1: S.shot_shelf(f'edit-ctrl{keys}')
        key(0x1B, 1.0)
        S.away(); S.open_shelf()
        got = S.cards(6)
        say('EDIT', f'ctrl+{keys}#{n}', J(dict(box=in_box, copied=copied, box_after=box2, cards=got, oldest_kept=want[-1] in got, same=got == want)))
        S.away()

# Shift+click, and まとめて貼る with Shift still down. A window that notes the
# modifiers that are down when its text box gets V.
FORM = r"""
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object Windows.Forms.Form; $f.Text = 'r7keys'; $f.StartPosition = 'Manual'
$f.Location = New-Object Drawing.Point(100, 420); $f.Size = New-Object Drawing.Size(800, 300)
$t = New-Object Windows.Forms.TextBox; $t.Multiline = $true; $t.Dock = 'Fill'
$t.Add_KeyDown({ param($s, $e) if ($e.KeyCode -eq 'V') { $f.Text = 'r7keys V+' + $e.Modifiers } })
$f.Controls.Add($t)
[Windows.Forms.Application]::Run($f)
"""
(W / 'keys.ps1').write_text(FORM, 'utf-8')
subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(W / 'keys.ps1')])
kw = find(lambda w: w[1].startswith('r7keys'), 40)[0]
time.sleep(2)
kids = []


def cb(c, _):
    n = ctypes.create_unicode_buffer(128); user32.GetClassNameW(c, n, 128)
    if '.EDIT.' in n.value.upper(): kids.append(c)
    return True


user32.EnumChildWindows(kw, EnumWindowsProc(cb), 0)
keys_app = lib.App(kw, kids[0], lib.pid_of(kw))


def title():
    b = ctypes.create_unicode_buffer(200); user32.GetWindowTextW(kw, b, 200); return b.value


for n, shift in enumerate((True, True, True, False, False, False), 1):
    fill(); keys_app.front(); keys_app.set(''); user32.SetWindowTextW(kw, 'r7keys')
    S.away(); S.open_shelf()
    _send(S.CTRL); S.click_at(S.point(0, 6, 'check')); _send(S.CTRL, True); time.sleep(0.8)
    _send(S.SHIFT); S.click_at(S.point(2, 6, 'check', bar=True)); time.sleep(0.8)
    if not shift: _send(S.SHIFT, True)
    l, t, r, b = S.rect()
    if n == 1: S.shot_shelf('selected')
    S.click_at((l + 8 + 70, b - 8 - 44 + 6 + 20)); time.sleep(1.5)
    seen = title()
    if shift: _send(S.SHIFT, True)
    say('PASTE', 'shift' if shift else 'noshift', n, J(seen), J(keys_app.text()))
    key(0x1B); S.away()
    if S.panel(): key(0x1B)

# pinned cards over a restart
fill(); S.away(); S.open_shelf(); S.pin(1, 6); S.pin(3, 6)
say('PINS', J(S.pins_file())); S.shot_shelf('pinned')
for n in (1, 2, 3):
    S.stop(); S.ensure(); S.away(); S.open_shelf()
    say('RESTART', n, J(S.cards(2)), J(S.pins_file()))
    if n == 1: S.shot_shelf('after-restart')
    S.away()
# the saved file held by another program while the shelf starts
k = ctypes.WinDLL('kernel32'); k.CreateFileW.restype = wintypes.HANDLE
for n in (1, 2):
    S.stop()
    before = S.pins_file()
    fh = k.CreateFileW(str(PROFILE / 'copy_shelf_pins.txt'), 0x80000000, 0, None, 3, 0, None)
    S.ensure(); time.sleep(2)
    k.CloseHandle(wintypes.HANDLE(fh))
    S.copy(f'while-held-{n}'); S.away(); S.open_shelf(); S.pin(0, 1); time.sleep(1)
    S.stop()
    after = S.pins_file()
    say('HELD', n, J(dict(before=before, after=after, old_pins_still_there=all(x in (after or []) for x in (before or [])[1:]))))
    S.ensure(); S.away(); S.open_shelf(); S.shot_shelf(f'held-{n}'); S.away()


# a taskbar that hides itself
class APPBARDATA(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('hWnd', wintypes.HWND), ('uCallbackMessage', wintypes.UINT), ('uEdge', wintypes.UINT),
                ('rc', wintypes.RECT), ('lParam', wintypes.LPARAM)]


d = APPBARDATA(); d.cbSize = ctypes.sizeof(d); d.lParam = 1
ctypes.windll.shell32.SHAppBarMessage(10, ctypes.byref(d)); time.sleep(3)
tray = S.win('Shell_TrayWnd'); say('TASKBAR', tray and tray[3], 'state', ctypes.windll.shell32.SHAppBarMessage(4, ctypes.byref(d)))
h = S.handle()[1]
move_abs((h[0] + h[2]) // 2, (h[1] + h[3]) // 2); time.sleep(0.3); mouse(0x0002); time.sleep(0.3)
sw, sh = screen_size()
for k_ in range(1, 21): move_abs((h[0] + h[2]) // 2 + (900 - (h[0] + h[2]) // 2) * k_ / 20, (h[1] + h[3]) // 2 + (sh - 3 - (h[1] + h[3]) // 2) * k_ / 20); time.sleep(0.03)
mouse(0x0004); time.sleep(1.0); key(0x1B); S.away(); time.sleep(3)
h = S.handle()[1]; say('BUTTON at bottom', h)


def top_at(x, y):
    w = user32.WindowFromPoint(wintypes.POINT(x, y)); w = user32.GetAncestor(w, 2)
    b = ctypes.create_unicode_buffer(128); user32.GetClassNameW(w, b, 128); return b.value


user32.WindowFromPoint.restype = wintypes.HWND
x, y = (h[0] + h[2]) // 2, sh - 5
for n in range(1, 4):
    move_abs(400, 500); time.sleep(2)
    move_abs(300, sh - 1); time.sleep(1.5); first = top_at(x, y)
    time.sleep(5); later = top_at(x, y); tr = S.win('Shell_TrayWnd')
    say('AUTOHIDE', n, J(dict(point=(x, y), at_once=first, after_5s=later, taskbar=tr and tr[3], button=S.handle()[1])))
    if n == 1: shot(f'taskbar-{VER}', (h[0] - 150, sh - 90, h[2] + 150, sh), full=True)
say('DONE shelf')
