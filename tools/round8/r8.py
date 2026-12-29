"""Eighth round, shared: the seventh round's browser harness with a page that
can be filled beforehand (and whose button can clear a field, as a send button
does), and clicks at a place inside the text."""
import pathlib, sys
R8 = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(R8.parent / 'round7'))
from r7 import *  # noqa
import r7, lib
r7.R7 = R8          # the page served is this folder's
import hashlib


def versions():
    for f in sorted(lib.DIR.glob('*tip*.dll')):
        say('VERSION file', f.name, hashlib.sha256(f.read_bytes()).hexdigest()[:16])


def start():
    lib.start(); versions()


def at_char(P, f, n):
    """The point between characters n-1 and n of the first line (MS Gothic 20px: 20px each)."""
    r = P.R[f]
    return P.at(r[0] + 5 + 20 * n, r[1] + 18)


def vals():
    return {k: x.replace('\n', '') for k, x in ask()['values'].items() if x.replace('\n', '')}


def val(f): return vals().get(f, '')


def submits(m):
    return sum(c.startswith('in COMMAND SUBMIT ') or c == 'in COMMAND SUBMIT' for c in calls(m))


def clean(P):
    focus(P.h)
    for _ in range(2): key(0x1B, 0.05)
    press(*P.margin()); time.sleep(0.15)
    for _ in range(2): key(0x1B, 0.05)
    ask('reset'); time.sleep(0.4)


def button(P): return P.at(P.R['button'][0] + 100, P.R['button'][1] + 18)
