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
# The field is a textarea in Edge: there the AI is given the text before the cursor
# (the old Notepad field does not give it), and the page can be read while composing.
import http.server, threading
PAGE = b"""<!doctype html><meta charset=utf-8><title>box</title><style>textarea{width:95%;height:300px;font-size:22px}</style>
<textarea autofocus spellcheck=false></textarea><script>
const t=document.querySelector('textarea');let id=0;
async function go(){try{const r=await (await fetch('/s',{method:'POST',body:JSON.stringify({id,v:t.value,f:document.activeElement==t&&document.hasFocus()})})).json();
if(r.id!=id){t.value=r.ctx;t.focus();t.setSelectionRange(t.value.length,t.value.length);id=r.id}}catch(e){}setTimeout(go,40)}go()</script>"""
WANT = dict(id=0, ctx=''); SEEN = {}; TICK = [0]
class Web(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, b, t):
        self.send_response(200); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.out(PAGE, 'text/html; charset=utf-8')
    def do_POST(self):
        SEEN.update(json.loads(self.rfile.read(int(self.headers['Content-Length'])))); TICK[0] += 1
        self.out(json.dumps(WANT).encode(), 'application/json')
def value():
    n = TICK[0]; end = time.time() + 3
    while TICK[0] < n + 2 and time.time() < end: time.sleep(0.01)
    if TICK[0] < n + 2: say('page does not answer')
    return SEEN.get('v', '')
def put(s):
    WANT['ctx'] = s; WANT['id'] += 1; end = time.time() + 5
    while (SEEN.get('id') != WANT['id'] or SEEN.get('v') != s) and time.time() < end: time.sleep(0.02)
    if SEEN.get('v') != s or not SEEN.get('f'): say('FIELD not ready', dict(SEEN)); focus(EH); click(300, 220); time.sleep(0.5)
    time.sleep(0.15)
def open_field():
    global EH
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web); threading.Thread(target=srv.serve_forever, daemon=True).start()
    exe = [x for x in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe') if os.path.exists(x)][0]
    subprocess.Popen([exe, '--no-first-run', '--no-default-browser-check', '--disable-features=msEdgeSidebarV2', '--user-data-dir=' + str(W / 'aj-edge'), '--app=http://127.0.0.1:%d/' % srv.server_port])
    EH = find(lambda w: w[2] == 'Chrome_WidgetWin_1' and 'box' in w[1], 40)[0]; time.sleep(4)
    place(EH, 60, 60, 900, 420); focus(EH); time.sleep(1); click(300, 220); time.sleep(1)
    user32.PostMessageW(EH, 0x0050, 0, user32.LoadKeyboardLayoutW('00000411', 1)); time.sleep(1)
    for n in range(4):       # a new browser starts in A: switch until kana comes out
        put('')
        for ch in 'tesuto': key(ch)
        time.sleep(1); v = value(); say('field', n, v); leave()
        if v and not re.search('[a-z]', v): break
        tap('kanji'); time.sleep(0.8)
    else: raise SystemExit('the field stays in A')
    shot('field')
how = os.environ['AJ']; i0, n0 = map(int, os.environ['SHARD'].split('/'))
items = json.loads((W / 'aj.json').read_text('utf-8'))
T = {}
def one(x):
    base = x['context_text'] if how == 'ctx' else ''
    for attempt in range(3):
        put(base); start = len(value())
        for ch in ''.join(SYM.get(c, c) for c in romaji(x['input'])): key(ch)
        time.sleep(0.9); live = value()[start:]
        t = time.perf_counter(); tap('space'); time.sleep(0.35); got = value()[start:]
        time.sleep(1.2); late = value()[start:]
        # what was typed, read back: a key the machine lost is typed again
        tap('esc'); time.sleep(0.15); tap('f6'); time.sleep(0.25); typed = value()[start:]
        leave(); time.sleep(0.1)
        same = nfkc(hira(typed)) == nfkc(hira(x['input']))
        if same: break
        say('KEYS', x['index'], attempt, typed)
    return live, got, late, same
# The owner's sentence (かった three ways), its parts, and others of the same kind.
def both(*w): return [x.replace('@', y) for x in w for y in ('あと', '後')]
ART = [('kusawokattaatoninekowokattanohanekonoesawokattakarada', both(*['草を刈った@に猫を飼ったのは%sの%sを買ったからだ' % (c, e) for c in ('猫', 'ネコ') for e in ('餌', 'エサ', 'えさ')])),
       ('kusawokatta', ['草を刈った']), ('nekowokatta', ['猫を飼った']), ('nekonoesawokatta', ['猫の餌を買った', '猫のエサを買った', '猫のえさを買った']),
       ('kusawokattaatoninekowokatta', both('草を刈った@に猫を飼った')),
       ('shibawokattaatoniinuwokatta', both('芝を刈った@に犬を飼った')),
       ('inuwokattakarainunofukuwokatta', ['犬を飼ったから犬の服を買った'])]
def article():
    for n in range(3):
        for i, (keys, want) in enumerate(ART, 1):
            put('')
            for ch in keys: key(ch)
            time.sleep(1.5); live = value(); i == 1 and n == 0 and shot('whole-live'); tap('space'); time.sleep(0.35); got = value(); time.sleep(1.2); late = value(); i == 1 and n == 0 and shot('whole-space')
            say('ART', n, i, 'live', live, 'space', got, 'late', late, 'ok', [nfkc(v).lower() in {nfkc(w).lower() for w in want} for v in (live, got, late)]); leave()
def vertical():
    place(EH, 60, 20, 900, 740); time.sleep(1); put('')
    for ch in 'kijinokousei': key(ch)
    time.sleep(1.5); say('vert', value()); shot('vert-live'); tap('space'); time.sleep(0.8); tap('space'); time.sleep(1.5)
    say('vert list', value(), [w for w in windows() if 'andidate' in w[2]]); shot('vert-list'); leave()
if how == 'vert': PAGE = PAGE.replace(b'width:95%;height:300px;font-size:22px', b'writing-mode:vertical-rl;width:800px;height:620px;font-size:26px')
open_field()
if how == 'art': article(); items = []
if how == 'vert': vertical(); items = []
for k, x in enumerate(items):
    if k % n0 != i0 or (how == 'noctx' and not x['context_text']): continue
    live, got, late, same = one(x); want = {nfkc(w) for w in x['expected_output']}
    r = {n: nfkc(v) in want for n, v in (('live', live), ('space', got), ('late', late))}
    g = 'with' if x['context_text'] else 'without'
    for n, v in r.items():
        a = T.setdefault((g, n), [0, 0]); a[0] += v; a[1] += 1
    say('AJ', json.dumps(dict(i=x['index'], g=g, keys=same, exact=got in x['expected_output'], **r, got=got, live_text=live, late_text=late if late != got else None), ensure_ascii=False))
for k, v in T.items(): say('AJTOTAL', how, *k, '%d/%d' % tuple(v))
