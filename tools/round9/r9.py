"""Ninth round, shared: the eighth round's harness with a page that can scroll
and says when the mouse was pressed."""
import pathlib, sys
R9 = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(R9.parent / 'round8'))
from r8 import *  # noqa
import r7, lib
r7.R7 = R9
PRE = '前から書いた文章です'
DOG = ('いぬ', '犬', 'イヌ', '戌', '狗', '居ぬ', '往ぬ')


def top_windows():
    return {w[0]: w[2] for w in windows()}


def left_windows():
    """What of the input method is still on the screen."""
    return [w[2] for w in windows() if w[2].startswith('Mozc') or (w[2].startswith('Sakiyomi') and 'CopyShelf' not in w[2])]


def button_at(x, y, down=0x0002, up=0x0004):
    move_abs(x, y); time.sleep(0.05); mouse(down); time.sleep(0.05); mouse(up)


def crashes():
    return ps("Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='Application Error','Application Hang'} "
              "-ErrorAction SilentlyContinue | ? { $_.Message -match 'chrome|msedge|electron|mozc' } | Measure-Object | % Count")


def events():
    return ps("Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='Application Error','Application Hang','Windows Error Reporting'} -ErrorAction SilentlyContinue "
              "| ? { $_.Message -match 'chrome|msedge|electron|mozc' } | select -First 6 | % { '{0:HH:mm:ss} {1} {2} :: {3}' -f $_.TimeCreated.ToUniversalTime(), $_.ProviderName, $_.Id, (($_.Message -replace '\\s+',' ') -replace '^(.{0,420}).*$','$1') }")


def health(P):
    """Is the browser's window still taking messages, and whose window is in front."""
    res = ctypes.c_size_t()
    ok = user32.SendMessageTimeoutW(P.h, 0, 0, 0, 0x0002, 3000, ctypes.byref(res))
    fg = user32.GetForegroundWindow()
    d = dict(hung=bool(user32.IsHungAppWindow(P.h)), answers=bool(ok), alive=P.proc.poll() is None,
             front=[c for h, c in top_windows().items() if h == fg])
    t = time.time()
    try:
        ask(); d['page_back_after'] = round(time.time() - t, 1)
    except Exception:
        try: time.sleep(20); ask(); d['page_back_after'] = 'over 20s'
        except Exception: d['page_back_after'] = 'never'
    return d
