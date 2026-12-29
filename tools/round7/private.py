"""private.py WORKDIR APP: in a private window (and then in an ordinary one),
with the typing history and the monthly recap on: commit by clicking away, by
picking a candidate with the mouse, by Enter, and the did-you-mean word."""
import ctypes.wintypes
from r7 import *  # noqa
APP = sys.argv[2]
lib.start()
serve()


class BLOB(ctypes.Structure):
    _fields_ = [('n', ctypes.wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_ubyte))]


def unseal(path):
    if not path.exists(): return None
    data = path.read_bytes()
    if data[:5] != b'SKYH1': return 'header ' + repr(data[:5])
    raw = (ctypes.c_ubyte * (len(data) - 5)).from_buffer_copy(data[5:])
    a, b = BLOB(len(data) - 5, raw), BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(a), None, None, None, None, 1, ctypes.byref(b)): return 'cannot open'
    return ctypes.string_at(b.p, b.n).decode('utf-8', 'replace')


def rows(name):
    f = PROFILE / name
    if not f.exists(): return []
    return [l.split('\t')[:4] for l in f.read_text('utf-8', 'replace').splitlines() if l and not l.startswith('#')]


def state(tag):
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(40)
    lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(3)
    h = unseal(PROFILE / 'typing_history.dat'); r = unseal(PROFILE / 'monthly_recap.dat')
    say('HISTORY', tag, J(h))
    say('RECAP', tag, J(r))
    for f in ('typo_learned.tsv', 'typo_fix_rejected.tsv'): say('FILE', tag, f, J(rows(f)))


c = config()
c.run_with_you_typing_history = True; c.run_with_you_monthly_recap = True; c.use_live_conversion = False
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)
say('CONFIG history', config().run_with_you_typing_history, 'recap', config().run_with_you_monthly_recap)
state('start')


def run_phase(private):
    tag = 'private' if private else 'ordinary'
    P = Page(APP, private)

    def begin(f):
        focus(P.h)
        for _ in range(2): key(0x1B, 0.05)
        press(*P.margin()); time.sleep(0.15); ask('reset'); time.sleep(0.45)
        press(*P.end_of(f)); time.sleep(0.6); CALLS.clear()

    def done(name, n):
        time.sleep(1.0)
        v = {k: x for k, x in ask()['values'].items() if x}
        keys = [c for c in calls(0) if c.startswith('in SEND_KEY')]
        say('T', f'{APP}/{tag}/{name}#{n}', J(dict(values=v, commands=[c for c in calls(0) if c.startswith('in COMMAND')],
                                                   key_private=sum(' private' in c for c in keys), keys=len(keys))))

    for n in (1, 2):
        begin('t'); typ('himawari'); time.sleep(1.2); press(*P.end_of('o')); done('click-other', n)
        begin('t'); typ('asagao'); time.sleep(1.2); press(*P.margin()); done('click-margin', n)
        if ask()['values']['t'] and cands(): press(*P.end_of('o')); time.sleep(0.8)
        begin('t'); typ('tanpopo'); time.sleep(1.0); key(0x20, 0.8); key(0x20, 1.0)
        w = cands(); say('CANDS', tag, n, J(w))
        if w:
            l, t_, r_, b = w[0]; press(l + (r_ - l) // 2, t_ + int((b - t_) * 0.3)); time.sleep(1.0)
            say('AFTER-PICK', tag, n, J(shown()), J(calls(0)[-4:]))
        press(*P.end_of('o')); done('mouse-pick', n)
        begin('t'); typ('ajisai'); time.sleep(1.0); key(0x20, 0.9); key(0x0D); done('enter', n)
    for n in (1, 2, 3):
        begin('t'); typ('otukaresamdesu'); time.sleep(1.2); key(0x20, 1.2); a = shown(); key(0x0D); done('didyoumean-enter', n)
        say('SPACE1', tag, n, J(a))
    for n, word in enumerate(('arigatuo', 'kakuninnoneagisimasu'), 1):
        begin('t'); typ(word); time.sleep(1.2); key(0x20, 1.2); a = shown(); key(0x20, 1.2); b = shown(); key(0x0D); done('didyoumean-space2', n)
        say('SPACE12', tag, word, J([a, b]))
    time.sleep(35)
    begin('t'); typ('a'); time.sleep(0.8); key(0x0D, 0.8)
    state(tag)
    P.close()


run_phase(True)
run_phase(False)
say('DONE private')
