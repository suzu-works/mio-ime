"""perf.py WORKDIR APP: how soon the page hears of a click, and what moving
the mouse costs, while nothing and while something is being typed."""
from r9 import *  # noqa
APP = sys.argv[2]
start(); serve()
say('CRASHES before', crashes())
P = Page(APP)
exe = {'chrome': 'chrome', 'edge': 'msedge'}[APP]


def cpu():
    return float(ps(f"(Get-Process {exe} -ErrorAction SilentlyContinue | Measure-Object CPU -Sum).Sum") or 0)


for mode in ('typing', 'live'):
    set_live(mode == 'live')
    for composing in (False, True):
        ms = []; moves = []
        for n in range(30):
            clean(P); press(*P.end_of('i')); time.sleep(0.4)
            if composing: typ('asita'); time.sleep(0.6)
            move_abs(*P.margin()); time.sleep(0.2)
            last = (ask()['downs'] or [0])[-1]
            t = time.time() * 1000; mouse(0x0002); time.sleep(0.05); mouse(0x0004); time.sleep(0.4)
            d = ask()['downs']
            if d and d[-1] != last: ms.append(round(d[-1] - t))
        for n in range(4):
            clean(P); press(*P.end_of('i')); time.sleep(0.4)
            if composing: typ('asita'); time.sleep(1.0)
            c0 = cpu(); t0 = time.time()
            for k in range(1500):
                move_abs(100 + (k * 7) % 900, 500 + (k * 3) % 200); time.sleep(0.002)
            time.sleep(0.5)
            moves.append((round(cpu() - c0, 2), round(time.time() - t0, 2), val('i') != '' if composing else True))
        ms.sort()
        say('R', f'{APP}/{mode}/{"composing" if composing else "idle"}', J(dict(clicks=len(ms), median=ms[len(ms) // 2] if ms else None, p90=ms[int(len(ms) * 0.9)] if ms else None, most=ms[-1] if ms else None, moves_cpu_sec_wall=moves)))
say('CRASHES after', crashes(), 'alive', P.proc.poll() is None)
say('DONE perf')
