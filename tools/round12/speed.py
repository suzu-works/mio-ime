"""speed.py WORKDIR (twelfth round): also typing at a person's speed and a newly
opened Notepad for every press; both versions on one machine, either first.
 the last letter and at once Space. How long until the
application hears the answer, and what it shows. Measured with x.msi; if
w/new.msi is another file, it is put over it and measured again."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'round6'))
from lib import *  # noqa
import lib, hashlib, statistics
NEW = W / 'new.msi'
UP = NEW.exists() and hashlib.sha256(NEW.read_bytes()).digest() != hashlib.sha256((W / 'x.msi').read_bytes()).digest()
SENTENCES = ('kusawokattaatoninekowokattanohanekonoesawokattakarada', 'sekiwotattesekiwosita', 'kyouhaiitenkidesune')
N = 20
HOOK = lib.HOOK.replace("send('in', ", "send({k: 'in', t: Date.now()}, ").replace("send('out', ", "send({k: 'out', t: Date.now()}, ")
assert "t: Date.now()" in HOOK
EV = []


def hook(pid):
    import frida

    def on_message(m, data):
        if m.get('type') != 'send': return say('frida', m)
        p = m['payload']
        try:
            if p['k'] == 'in':
                i = cp.Input(); i.ParseFromString(data)
                if i.type == cp.Input.SEND_KEY:
                    EV.append(('in', p['t'], 'SPACE' if i.key.HasField('special_key') and i.key.special_key == type(i.key).SPACE else 'key'))
                elif i.type == cp.Input.SEND_COMMAND: EV.append(('cmd', p['t'], cp.SessionCommand.CommandType.Name(i.command.type)))
            else:
                o = cp.Output(); o.ParseFromString(data)
                EV.append(('out', p['t'], ''.join(s.value for s in o.preedit.segment) if o.HasField('preedit') else None))
        except Exception as e:
            say('unparsed', str(e)[:60])
    s = frida.attach(pid).create_script(HOOK); s.on('message', on_message); s.load()


def shown(upto):
    for k, t, x in reversed(EV[:upto]):
        if k == 'out' and x is not None: return x
    return ''


def cpu_times():
    t = [wintypes.FILETIME() for _ in range(3)]
    ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, t))
    return [(x.dwHighDateTime << 32) + x.dwLowDateTime for x in t]


def one(a, s, gap=0.06, before=0.02, tag=''):
    a.front(); esc(); a.set(); time.sleep(0.4); EV.clear()
    for ch in s[:-1]: tap(ch, 0.01); time.sleep(gap)
    tap(s[-1], 0.01); time.sleep(before)
    c0 = cpu_times(); pressed = time.time() * 1000
    tap('space', 0.01); time.sleep(2.5)
    c1 = cpu_times()
    i = next(n for n, e in enumerate(EV) if e[0] == 'in' and e[2] == 'SPACE')
    o = next(n for n in range(i + 1, len(EV)) if EV[n][0] == 'out')
    r = dict(ms=round(EV[o][1] - pressed), server_ms=EV[o][1] - EV[i][1], before=shown(i), at_space=shown(o + 1), later=shown(len(EV)))
    if r['ms'] > 1000:
        busy = 100 - 100 * (c1[0] - c0[0]) / max(1, (c1[1] - c0[1]) + (c1[2] - c0[2]))
        say('SLOW', tag, J(dict(keys=s[:8], ms=r['ms'], server_ms=r['server_ms'], cpu_percent_over_2s=round(busy),
                                timeline=[(e[0], round(e[1] - pressed), (e[2] or '')[:12]) for e in EV[max(0, i - 10):o + 4]])))
    esc(); a.set(); time.sleep(0.2)
    return r


def version():
    return ps(f"(Get-Item '{lib.DIR}\\mozc_server.exe').VersionInfo.FileVersion")


def report(ver, load, got):
    for s, rs in got.items():
        say('SPEED', ver, load, s, J(dict(n=len(rs), median=statistics.median(r['ms'] for r in rs), most=max(r['ms'] for r in rs),
                                          server_median=statistics.median(r['server_ms'] for r in rs), server_most=max(r['server_ms'] for r in rs))))
        for field in ('before', 'at_space', 'later'):
            c = {}
            for r in rs: c[r[field]] = c.get(r[field], 0) + 1
            say('TEXT', ver, load, s, field, J(c))
        say('ALL', ver, load, s, J([r['ms'] for r in rs]))


def measure(ver):
    a = lib.notepad(); hook(a.pid)
    # the AI's answer given time, so that it is loaded and seen to work
    for round_ in (1, 2):
        for s in SENTENCES:
            a.front(); esc(); a.set(); EV.clear()
            for ch in s: tap(ch, 0.01); time.sleep(0.06)
            time.sleep(3.5)
            say('R', f'{ver}/waited#{round_}', J(dict(keys=s, text=shown(len(EV)))))
            esc(); a.set()
    say('zenz processes', ps("Get-Process mozc_zenz_scorer,llama-server -ErrorAction SilentlyContinue | % ProcessName"), 'cpus', os.cpu_count())
    for load, gap, before in (('idle', 0.06, 0.02), ('busy', 0.06, 0.02), ('human', 0.11, 0.3)):
        burn = [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(os.cpu_count())] if load == 'busy' else []
        time.sleep(3)
        got = {s: [] for s in SENTENCES}
        try:
            for n in range(N):
                for s in SENTENCES:
                    try: got[s].append(one(a, s, gap, before, f'{ver}/{load}#{n}'))
                    except Exception as e: say('R', f'{ver}/{load}/error', J(dict(keys=s, error=repr(e)[:100]))); esc(); a.set()
        finally:
            for p in burn: p.kill()
        report(ver, load, got)
    a.close()
    # a newly opened Notepad for every press: nothing asked before is remembered
    got = {s: [] for s in SENTENCES[:2]}
    for n in range(N):
        for s in SENTENCES[:2]:
            b = lib.notepad(); hook(b.pid)
            try: got[s].append(one(b, s, 0.06, 0.02, f'{ver}/first#{n}'))
            except Exception as e: say('R', f'{ver}/first/error', J(dict(keys=s, error=repr(e)[:100])))
            b.close()
    report(ver, 'first', got)


ORDER = os.environ['ORDER']          # ab: x then w/new.msi over it; ba: x removed first
start()
measure(version())
if ORDER == 'ab':
    r = run('msiexec', '/i', str(NEW), '/qn', '/norestart'); time.sleep(20)
    say('msiexec', r.returncode, version())
    subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
else:
    r = run('msiexec', '/x', str(W / 'x.msi'), '/qn', '/norestart'); time.sleep(20)
    say('msiexec removed', r.returncode)
    os.replace(NEW, W / 'x.msi'); lib.install()
measure(version())
say('DONE speed')
