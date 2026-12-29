"""The settings window's first page for the web site: the client area at
920x680, light and dark, on a fresh profile."""
import winreg
from r7 import *  # noqa
from pywinauto import Desktop
lib.start()
set_scale(100); time.sleep(3)
for h, title, cls, _ in windows():
    if cls not in ('Shell_TrayWnd', 'Progman', 'WorkerW') and title: user32.ShowWindow(h, 6)
user32.GetForegroundWindow.restype = wintypes.HWND


def theme(light):
    k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize')
    for n in ('AppsUseLightTheme', 'SystemUsesLightTheme'): winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, int(light))
    time.sleep(2)


for light, name in ((True, 'settings'), (False, 'settings-dark')):
    theme(light)
    subprocess.Popen([str(lib.DIR / 'mozc_tool.exe'), '--mode=config_dialog']); time.sleep(8)
    w = [w for w in Desktop(backend='uia').windows() if 'mio の設定' in w.window_text()][0]
    h = w.handle
    c, r = wintypes.RECT(), wintypes.RECT()
    for _ in range(3):
        user32.GetClientRect(h, ctypes.byref(c)); user32.GetWindowRect(h, ctypes.byref(r))
        user32.SetWindowPos(h, 0, 100, 40, 920 + (r.right - r.left - c.right), 680 + (r.bottom - r.top - c.bottom), 0x0040); time.sleep(2)
    nav = [x for x in w.descendants(control_type='CheckBox') if x.window_text() == '入力の補助']
    if nav:
        q = nav[0].rectangle(); click((q.left + q.right) // 2, (q.top + q.bottom) // 2); time.sleep(1)
    focus(h); move_abs(1500, 900); time.sleep(2)
    user32.GetClientRect(h, ctypes.byref(c)); p = wintypes.POINT(0, 0); user32.ClientToScreen(h, ctypes.byref(p))
    say('client', c.right, c.bottom, 'at', p.x, p.y)
    shot(f'{name}-{VER}', (p.x, p.y, p.x + c.right, p.y + c.bottom), full=True)
    w.close(); time.sleep(3)
say('DONE sitepic')
