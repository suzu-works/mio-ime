"""Tenth round, shared: Notepad, きょうは, the gray continuation, and the menu of
the あ icon in the taskbar."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'round6'))
from lib import *  # noqa
import lib, hashlib
from protocol import config_pb2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'round7'))
import shelflib as S
a = None
u = ctypes.WinDLL('user32', use_last_error=True)
u.SendMessageW.restype = ctypes.c_void_p; u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]
u.GetMenuItemCount.argtypes = [ctypes.c_void_p]
u.GetMenuStringW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT]
u.GetMenuState.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.UINT]
u.GetMenuItemRect.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(wintypes.RECT)]


def open_notepad(y=80):
    global a
    a = lib.notepad(100, y); lib.hook(a.pid)
    return a


def settings():
    c = config()
    d = dict(plain_saved=disk().get('1101'), live=c.use_live_conversion)
    if 'run_with_you_plain_mode' in c.DESCRIPTOR.fields_by_name:
        d['plain'] = c.run_with_you_plain_mode
    return d


def disk():
    """The settings file itself, read with the released build's definitions."""
    f = PROFILE / 'config1.db'
    if not f.exists(): return {}
    c = config_pb2.Config(); c.ParseFromString(f.read_bytes())
    d = {}
    if 'run_with_you_plain_mode' in c.DESCRIPTOR.fields_by_name:
        d['1101'] = c.run_with_you_plain_mode if c.HasField('run_with_you_plain_mode') else None
    return d


def shown():
    """What the application was last told to show while typing (WM_GETTEXT leaves it out)."""
    for d, n, x in reversed(CALLS):
        if d == 'out' and ('"pre"' in n or '"result"' in n):
            return json.loads(n).get('pre', '')
    return ''


def ime_windows():
    return [w[2] for w in windows() if w[2].startswith(('Mozc', 'Sakiyomi'))]


def kyouha(tag, picture=False):
    a.front(); esc(); a.set(); CALLS.clear()
    letters('kyouha'); time.sleep(1.4)
    text = shown()
    cands = ([json.loads(c[1]).get('cands') for c in CALLS if c[0] == 'out' and 'cands' in c[1]] or [None])[-1]
    if picture: shot(f'{tag}', (60, 60, 940, 560))
    say('R', tag, J(dict(kyouha=text, cands=(cands or [])[:5], mode=NOW['mode'], **settings())))
    esc(); a.set(); time.sleep(0.3)
    return text


def teach():
    for _ in range(2):
        a.front(); esc(); a.set(); letters('siryouwookuttekudasai'); time.sleep(1.5); tap('enter'); time.sleep(1.5); esc(); a.set()


def gray(tag, picture=False):
    a.front(); esc(); a.set(); CALLS.clear()
    letters('siryou'); time.sleep(1.2); tap('space'); time.sleep(1.8)
    text = shown()
    shot(f'gray-{tag}', (60, 60, 940, 560))
    say('R', 'gray-' + tag, J(dict(text=text, field=a.text(), outs=[c[1][:200] for c in CALLS if c[0] == 'out'][-2:])))
    esc(); a.set(); time.sleep(0.3)
    return text


def procs():
    return ps("Get-Process mozc*,mio* -ErrorAction SilentlyContinue | % { $_.ProcessName + ':' + $_.Id }").split()


def events():
    return ps("Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='Application Error','Application Hang'} -ErrorAction SilentlyContinue "
              "| ? { $_.Message -match 'notepad|mozc|chrome|msedge' } | select -First 5 | % { (($_.Message -replace '\\s+',' ') -replace '^(.{0,300}).*$','$1') }")


# ---- the menu of the あ icon ----
def icon():
    from pywinauto import Desktop
    tray = Desktop(backend='uia').window(class_name='Shell_TrayWnd')
    found = [(e.window_text(), e.rectangle()) for e in tray.descendants() if e.window_text()]
    for pick in (lambda n: 'mio' in n and 'IME' in n, lambda n: 'IME mode' in n or 'IME モード' in n,
                 lambda n: n.startswith(('あ', 'A ')), lambda n: 'mio' in n, lambda n: 'IME' in n):
        hit = [r for n, r in found if pick(n)]
        if hit: return hit[0]
    say('TRAY', J([(n[:70], str(r)) for n, r in found]))
    raise RuntimeError('no input mode icon')


def open_menu():
    a.front(); esc(); time.sleep(0.5)
    r = icon()
    move_abs((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(0.6)
    mouse(0x0008); time.sleep(0.1); mouse(0x0010); time.sleep(2)
    hs = [w[0] for w in windows() if w[2] == '#32768']
    if not hs:
        shot(f'nomenu', (900, 500, 1920, 1080))
        raise RuntimeError('no menu')
    h = hs[0]; hm = u.SendMessageW(h, 0x01E1, None, None)
    items = []
    for i in range(u.GetMenuItemCount(hm)):
        b = ctypes.create_unicode_buffer(128); u.GetMenuStringW(hm, i, b, 128, 0x400)
        rc = wintypes.RECT(); u.GetMenuItemRect(None, hm, i, ctypes.byref(rc))
        items.append((b.value, ((rc.left + rc.right) // 2, (rc.top + rc.bottom) // 2), bool(u.GetMenuState(hm, i, 0x400) & 8)))
    wr = wintypes.RECT(); user32.GetWindowRect(h, ctypes.byref(wr))
    return items, (wr.left, wr.top, wr.right, wr.bottom)


def look_menu(tag):
    items, r = open_menu()
    say('MENU', tag, J([n + (' ✓' if c else '') for n, _, c in items]), 'rect', J(r))
    shot(f'menu-{tag}', (r[0] - 4, r[1] - 4, r[2] + 4, r[3] + 4), full=True)
    key(0x1B, 0.5)
    return [n for n, _, _ in items]


def press_item(tag, name):
    """Press one item and say what came of it."""
    before = {w[0] for w in windows()}; p0 = set(procs()); s0 = settings()
    f = PROFILE / 'config1.db'; h0 = hashlib.sha256(f.read_bytes()).hexdigest()[:12] if f.exists() else None
    if name == 'コピー棚':
        S.ensure(); S.copy('card-for-the-menu'); S.away(); time.sleep(3)
        say('shelf panel before', bool(S.panel()))
    items, _ = open_menu()
    hit = [x for x in items if name in x[0]]
    if not hit: return say('R', f'item-{tag}-{name}', J(dict(missing=True)))
    click(*hit[0][1])
    if name == 'コピー棚':
        seen = []
        for k in range(6):
            time.sleep(0.5); p = S.panel(); seen.append(bool(p) and bool(user32.IsWindowVisible(p[0])))
        say('shelf panel after', J(seen)); S.shot_shelf(f'item-shelf-{tag}')
    time.sleep(7)
    new = [(w[2], w[1][:40]) for w in windows() if w[0] not in before and w[1]]
    say('R', f'item-{tag}-{name}', J(dict(windows=new, started=sorted(set(procs()) - p0), before=s0, after=settings(),
                                          file_changed=h0 != (hashlib.sha256(f.read_bytes()).hexdigest()[:12] if f.exists() else None),
                                          app_alive=bool(ps(f"Get-Process -Id {a.pid} -ErrorAction SilentlyContinue | % Id")))))
    shot(f'item-{tag}-{len(name)}-{ITEM_NO.get(name, 0)}', (0, 0, 1920, 1080))
    # close what it opened
    for w in windows():
        if w[0] not in before and w[1] and not w[2].startswith('Sakiyomi'): user32.PostMessageW(w[0], 0x0010, 0, 0)
    time.sleep(1.5); ps('Get-Process mozc_tool -ErrorAction SilentlyContinue | Stop-Process -Force'); time.sleep(1)


ITEMS = ('コピー棚', '月末まとめ', 'モジレコ', 'mio の設定', '更新を確認', 'mio について')
ITEM_NO = {n: i for i, n in enumerate(ITEMS + ('標準変換',))}


def set_config(**kw):
    c = config()
    for k, v in kw.items(): setattr(c, k, v)
    i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); ipc(i); time.sleep(1)


def upgrade(new, prelaunch=False):
    r = run('msiexec', '/i', str(new), '/qn', '/norestart'); time.sleep(20)
    say('msiexec', r.returncode, 'VERSION after', ps(f"(Get-Item '{lib.DIR}\\mozc_server.exe').VersionInfo.FileVersion"), J(procs()))
