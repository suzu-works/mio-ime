"""Where do next words show on 1.2.58: full outputs after Enter."""
from lib import *  # noqa
import lib
from google.protobuf import text_format

start()
a = lib.notepad(); lib.hook(a.pid)
raw = lib.describe


def describe(kind, data):
    if kind == 'out':
        o = cp.Output(); o.ParseFromString(data)
        if o.HasField('result'):
            say('OUT result', o.result.value, 'cands', J([c.value for c in o.candidate_window.candidate]) if o.HasField('candidate_window') else None)
    elif kind == 'in':
        m = cp.Input(); m.ParseFromString(data)
        if m.type == cp.Input.SEND_KEY and m.key.special_key == cp.KeyEvent.ENTER:
            say('IN ENTER', text_format.MessageToString(m.context, as_utf8=True).replace('\n', ' ')[:300])
        if m.type in (cp.Input.SET_REQUEST,):
            say('IN', text_format.MessageToString(m, as_utf8=True).replace('\n', ' ')[:300])
    return raw(kind, data)


lib.describe = describe
say(ps("Set-Clipboard -Value '紫陽花の栞'"))
for i in range(4):
    for n in (0, 1, 2, 3):
        for k in ('kazamidori', 'womiru'):
            letters(k); time.sleep(1.2)
            for _ in range(n): tap('space'); time.sleep(0.6)
            tap('enter'); time.sleep(1.6)
            say('AFTER', i, 'spaces', n, k, J(a.text())[-40:], 'windows', len(cand_windows()))
            if cand_windows(): shot(f'probe-{i}-{n}-{k}', (100, 80, 900, 420))
say('DONE')
