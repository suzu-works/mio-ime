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
            say('OUT', text_format.MessageToString(o, as_utf8=True).replace('\n', ' ')[:900])
    elif kind == 'in':
        m = cp.Input(); m.ParseFromString(data)
        if m.type == cp.Input.SEND_KEY and m.key.special_key == cp.KeyEvent.ENTER:
            say('IN ENTER', text_format.MessageToString(m.context, as_utf8=True).replace('\n', ' ')[:300])
        if m.type in (cp.Input.SET_REQUEST,):
            say('IN', text_format.MessageToString(m, as_utf8=True).replace('\n', ' ')[:300])
    return raw(kind, data)


lib.describe = describe
say(ps("Set-Clipboard -Value '紫陽花の栞'"))
for i in range(5):
    for k in ('osewaninatte', 'orimasu', 'kyouhaiitennkidesu'):
        a.front() if i == 0 and k == 'osewaninatte' else None
        letters(k); time.sleep(1.2); tap('enter'); time.sleep(1.6)
        say('AFTER', i, k, J(a.text()), 'windows', cand_windows(), [w[2] for w in windows() if w[2].startswith('Mio') or w[2].startswith('Mozc')])
        if i in (0, 4): shot(f'probe-{i}-{k}', (100, 80, 900, 420))
say('CONFIG', str(config()).replace('\n', ' '))
say('DONE')
