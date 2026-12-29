"""What was learned in the last seconds before the server ends is still there
after it starts again. Each kind is taught twice: a first one (written at
once) and a second one inside the 30 seconds between writes."""
from r7 import *  # noqa
lib.start()
c = config(); c.use_live_conversion = False; c.use_zenz_live_correction = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)
a = lib.notepad(); lib.hook(a.pid)


def rows(name):
    f = PROFILE / name
    if not f.exists(): return None
    return [l.split('\t')[:4] for l in f.read_text('utf-8', 'replace').splitlines() if l and not l.startswith('#')]


FILES = ['app_conversion_memory.tsv', 'typo_learned.tsv', 'typo_fix_rejected.tsv', 'number_style_learned.tsv', 'continuation_learned.tsv']


def show(tag):
    for n in FILES:
        r = rows(n); say('FILE', tag, n, None if r is None else len(r), J(r if r is None or len(r) < 20 else r[-20:]))


def fresh(): a.front(); esc(); a.set(); CALLS.clear()


def pick(keys, word, force=False):
    fresh(); typ(keys); time.sleep(1.0)
    for n in range(14):
        if shown() == word and (n or not force): break
        key(0x20, 0.6)
    ok = shown() == word; key(0x0D, 0.6); say('PICK', keys, word, ok)


def slip(keys, reading, word):
    fresh(); typ(keys); time.sleep(0.9); esc(); a.set(); time.sleep(0.2); pick(reading, word)


def reject(keys):
    fresh(); typ(keys); time.sleep(1.4); was = shown(); key(0x08, 0.9); say('REJECT', keys, J([was, shown()]))


def server():
    return ps("Get-Process mozc_server -ErrorAction SilentlyContinue | % { '' + $_.Id + ' ' + $_.StartTime.ToString('T') }")


def look(tag):
    out = {}
    for keys, spaces in (('kouenn', 1), ('kikann', 1), ('3', 1), ('5', 1), ('kousrei', 1), ('arigatougosaimasu', 0), ('ohayougozaimasu', 0)):
        fresh(); typ(keys); time.sleep(1.4); seen = [shown()]
        for _ in range(spaces): key(0x20, 0.9); seen.append(shown())
        esc(); a.set(); out[keys] = seen
    say('LOOK', tag, J(out))


look('fresh')
def numbers():
    for k in ('3', '5'):
        fresh(); typ(k); time.sleep(0.9); key(0x20, 0.6); key(0x20, 0.6); key(0x0D, 0.6); say('NUMBER', k, a.text())


# one of each kind, then 31 seconds, then one of each again (each file is
# written then), then more, inside the 30 seconds, and the server ends at once
for _ in range(2): pick('kouenn', '公演')
numbers()
reject('arigatougosaimasu')
slip('kousrei', 'kousei', '更生')
time.sleep(31)
pick('kouenn', '公演'); numbers(); reject('arigatougosaimasu'); slip('kousrei', 'kousei', '更生')
t0 = time.time()
show('first')
for _ in range(2): pick('kikann', '帰還')
fresh(); typ('kakuninnoneagisimasu'); time.sleep(1.1); key(0x20, 0.9); x = shown(); key(0x20, 0.9); say('SPACE2', J([x, shown()])); key(0x0D, 0.5)
slip('kousrei', 'kousei', '更生')
show('before-end')
say('server', server(), 'seconds since first', int(time.time() - t0))
lib.ipc(cp.Input(type=cp.Input.SHUTDOWN)); time.sleep(5)
say('server after shutdown', J(server()))
show('after-end')
subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(10)
fresh(); typ('a'); time.sleep(1.0); esc(); a.set()
say('server again', server())
c = config(); say('CONFIG live', c.use_live_conversion)
look('after-restart')
show('after-restart')
say('DONE sync')
