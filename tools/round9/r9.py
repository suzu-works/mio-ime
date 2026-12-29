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
