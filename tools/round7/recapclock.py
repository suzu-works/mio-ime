"""月末まとめ when the clock goes back to the month before and returns: does
each month keep its numbers?"""
import ctypes.wintypes, datetime, re
from r7 import *  # noqa
lib.start()
c = config(); c.run_with_you_monthly_recap = True; c.use_live_conversion = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)
a = lib.notepad()


class BLOB(ctypes.Structure):
    _fields_ = [('n', ctypes.wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_ubyte))]


def unseal(path):
    data = path.read_bytes()
    raw = (ctypes.c_ubyte * (len(data) - 5)).from_buffer_copy(data[5:])
    x, b = BLOB(len(data) - 5, raw), BLOB()
    ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(x), None, None, None, None, 1, ctypes.byref(b))
    return ctypes.string_at(b.p, b.n).decode('utf-8', 'replace')


def state(tag):
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(65)
    a.front(); a.set(); typ('a'); time.sleep(0.5); key(0x0D, 0.8); a.set()
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(5)
    out = {}
    for f in sorted(PROFILE.glob('monthly_recap*.dat')):
        out[f.name] = [f"{m} chars={n}" for m, n in re.findall(r'month\t(\S+)\nchars\t(\d+)', unseal(f))]
    say('STATE', tag, datetime.date.today().isoformat(), J(out))


def commits(n):
    for _ in range(n):
        a.front(); a.set(); typ('kaiginosiryou'); time.sleep(0.8); key(0x20, 0.6); key(0x0D, 0.8); a.set()


def move(days):
    ps(f'Set-Date -Date (Get-Date).AddDays({days}) | Out-Null'); time.sleep(3)


ps('Stop-Service w32time -Force')
commits(5); state('this-month')
move(-40); commits(2); state('back1')
move(40); commits(1); state('forward1')
move(-40); commits(1); state('back2')
move(40); commits(1); state('forward2')
say('DONE recapclock')
