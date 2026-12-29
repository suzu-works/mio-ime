# Run inside pair.py (mode "aj"): AJIMEE-Bench, all 200 items, typed key by key.
# The text before the cursor is put into the field first; nothing is committed, so
# one item does not teach the next. AJ=ctx|noctx, SHARD=i/n.
import unicodedata
from keys import hira
nfkc = lambda s: unicodedata.normalize('NFKC', s).replace(' ', '')
hkl = user32.LoadKeyboardLayoutW('00000411', 1)
user32.VkKeyScanExW.argtypes = [wintypes.WCHAR, wintypes.HANDLE]; user32.VkKeyScanExW.restype = ctypes.c_short
user32.LoadKeyboardLayoutW.restype = wintypes.HANDLE; hkl = user32.LoadKeyboardLayoutW('00000411', 1)
SYM = {'「': '[', '」': ']', '（': '(', '）': ')', '『': 'z[', '』': 'z]', '…': 'z.'}
def key(ch):
    v = user32.VkKeyScanExW(ch, hkl) & 0xFFFF; vk, sh = v & 0xFF, v >> 8 & 1
    if sh: _send(0x10); time.sleep(0.02)
    _send(vk); time.sleep(0.012); _send(vk, True)
    if sh: time.sleep(0.02); _send(0x10, True)
    time.sleep(GAP)
def put(s):
    user32.SendMessageW(edit, 0x000C, 0, ctypes.c_wchar_p(s)); n = len(s)
    user32.SendMessageW(edit, 0x00B1, n, n); time.sleep(0.25)
how = os.environ['AJ']; i0, n0 = map(int, os.environ['SHARD'].split('/'))
items = json.loads((W / 'aj.json').read_text('utf-8'))
T = {}
def one(x):
    base = x['context_text'] if how == 'ctx' else ''
    for attempt in range(3):
        put(base); start = len(text())
        for ch in ''.join(SYM.get(c, c) for c in romaji(x['input'])): key(ch)
        time.sleep(0.9); live = text()[start:]
        t = time.perf_counter(); tap('space'); time.sleep(0.35); got = text()[start:]
        time.sleep(1.2); late = text()[start:]
        # what was typed, read back: a key the machine lost is typed again
        tap('esc'); time.sleep(0.15); tap('f6'); time.sleep(0.25); typed = text()[start:]
        leave(); time.sleep(0.1)
        same = nfkc(hira(typed)) == nfkc(hira(x['input']))
        if same: break
        say('KEYS', x['index'], attempt, typed)
    return live, got, late, same
# The four sentences PC Watch typed into other IMEs (2026-12-28), three times each,
# then its look at vertical writing.
ART = [('sumomomomomomomomonouti', ['李も桃も桃のうち']), ('kishanokishagakishadekishasita', ['貴社の記者が汽車で帰社した']),
       ('gittohabunoishu-wokakuninsiteshuusei', ['GitHubのIssueを確認して修正', 'GitHubのイシューを確認して修正']),
       ('kijinokouseiwokimegenkouwokakiagetekouseiwotanomu', ['記事の構成を決め原稿を書き上げて校正を頼む'])]
def article():
    for n in range(3):
        for i, (keys, want) in enumerate(ART, 1):
            put('')
            for ch in keys: key(ch)
            time.sleep(1.5); live = text(); tap('space'); time.sleep(0.35); got = text(); time.sleep(1.2); late = text()
            say('ART', n, i, 'live', live, 'space', got, 'late', late, 'ok', [nfkc(v).lower() in {nfkc(w).lower() for w in want} for v in (live, got, late)]); leave()
    h = edge('vert'); p = W / 'box.html'
    p.write_text('<meta charset=utf-8><title>box v</title><style>textarea{writing-mode:vertical-rl;width:800px;height:640px;font-size:26px}</style><textarea autofocus></textarea>', 'utf-8')
    place(h, 60, 20, 900, 740); focus(h); time.sleep(0.5); tap_code(0x74); time.sleep(3); click(400, 400); time.sleep(1)
    for ch in 'kijinokousei': key(ch)
    time.sleep(1.5); shot('vert-live'); tap('space'); time.sleep(0.8); tap('space'); time.sleep(1.2); shot('vert-list'); leave()
if how == 'art': article(); items = []
for k, x in enumerate(items):
    if k % n0 != i0 or (how == 'noctx' and not x['context_text']): continue
    live, got, late, same = one(x); want = {nfkc(w) for w in x['expected_output']}
    r = {n: nfkc(v) in want for n, v in (('live', live), ('space', got), ('late', late))}
    g = 'with' if x['context_text'] else 'without'
    for n, v in r.items():
        a = T.setdefault((g, n), [0, 0]); a[0] += v; a[1] += 1
    say('AJ', json.dumps(dict(i=x['index'], g=g, keys=same, exact=got in x['expected_output'], **r, got=got, live_text=live, late_text=late if late != got else None), ensure_ascii=False))
for k, v in T.items(): say('AJTOTAL', how, *k, '%d/%d' % tuple(v))
