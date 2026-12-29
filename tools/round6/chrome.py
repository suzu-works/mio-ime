"""sel.py WORKDIR APP TARGETS METHODS MODES CLICKS
Select words in Chrome (or Edge, Notepad) with the mouse, click somewhere else,
press a key, and record what the IME was asked and what arrived. The calls the
text service makes to the server are read from the browser process (frida), so
nothing has to be built."""
import ctypes, glob, http.server, json, os, pathlib, subprocess, sys, threading, time
from ctypes import wintypes
HERE = pathlib.Path(__file__).resolve().parent.parent / 'chrome_select'
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(pathlib.Path(__file__).resolve().parent))
VER = os.environ['VER']
from winput import *  # noqa
from winput import _send
W = pathlib.Path(sys.argv[1]).resolve()
APP = sys.argv[2]
TARGETS, METHODS, MODES, CLICKS = [a.split(',') for a in sys.argv[3:7]]
# what is done between the selection and the click; 'busy' makes the page slow
PRES = sys.argv[7].split(',') if len(sys.argv) > 7 else ['none']
LOAD = sys.argv[8] if len(sys.argv) > 8 else 'idle'
sys.path.insert(0, str(W / 'pb'))
from protocol import commands_pb2 as cp
LOW = pathlib.Path(os.environ['USERPROFILE']) / 'AppData/LocalLow'
MS_TIP = '0411:{03B5835F-F03C-411B-9CE2-AA23E1171E36}{A76C93D9-5523-4E90-AAFA-4DB112F9AC76}'
WORDS = {'p': '蜃気楼', 'i': '万華鏡', 't': '風見鶏', 'c': '灯台守', 'n': '万華鏡'}
ACTIONS = sys.argv[9].split(',') if len(sys.argv) > 9 else ['none', 'henkan', 'space', 'eisu', 'a', 'kyou']
LOOK = len(sys.argv) > 9          # print every try, and picture the screen
DELAYS = [0.03, 0.15, 0.8]        # between the click and the key, one per try


def run(*a): return subprocess.run(a, capture_output=True, timeout=600)
def ps(c):
    r = run('powershell', '-NoProfile', '-Command', c); return (r.stdout + r.stderr).decode('mbcs', 'replace').strip()


def install():
    before = {(t[0], t[1]) for t in tips()}
    r = run('msiexec', '/i', str(W / 'x.msi'), '/qn', '/norestart')
    clsid, prof, _ = [t for t in tips() if (t[0], t[1]) not in before][0]
    install_tip(clsid, prof)
    tip = f'0411:{clsid}{prof}'
    ps("$l = New-WinUserLanguageList ja-JP; $l[0].InputMethodTips.Clear(); "
       f"$l[0].InputMethodTips.Add('{tip}'); $l[0].InputMethodTips.Add('{MS_TIP}'); "
       f"$l.Add('en-US'); Set-WinUserLanguageList $l -Force; Set-WinDefaultInputMethodOverride -InputTip '{tip}'")
    broker = [p for b in (r'C:\Program Files', r'C:\Program Files (x86)') for p in glob.glob(b + r'\*\*_broker.exe')][0]
    d = pathlib.Path(broker).parent
    say('installed', r.returncode, ps(f"(Get-Item '{d}\\mozc_server.exe').VersionInfo.FileVersion"),
        ps(f"(Get-Item '{broker}').VersionInfo.ProductVersion"))
    (LOW / 'Mozc').mkdir(parents=True, exist_ok=True); (LOW / 'Mozc/welcome_shown.txt').write_text('1')
    subprocess.Popen([broker, '--mode=prelaunch_processes']); time.sleep(12)


# ---- the calls of the text service ----
HOOK = r"""
const k = Process.getModuleByName('kernelbase.dll');
const pipes = {}, reads = {};
Interceptor.attach(k.getExportByName('CreateFileW'), {
  onEnter(a) { this.n = a[0].readUtf16String(); },
  onLeave(r) { if (this.n && this.n.indexOf('\\\\.\\pipe\\') === 0 && this.n.endsWith('.session')) pipes[r.toString()] = 1; else delete pipes[r.toString()]; }
});
Interceptor.attach(k.getExportByName('WriteFile'), {
  onEnter(a) { if (pipes[a[0].toString()]) send('in', a[1].readByteArray(a[2].toInt32())); }
});
Interceptor.attach(k.getExportByName('ReadFile'), {
  onEnter(a) { this.p = null; if (!pipes[a[0].toString()]) return; this.p = a[1]; this.n = a[3]; this.o = a[4];
    if (!this.o.isNull()) reads[this.o.toString()] = a[1]; },
  onLeave(r) { if (this.p && r.toInt32() && !this.n.isNull()) { const n = this.n.readU32(); if (n) { send('out', this.p.readByteArray(n)); delete reads[this.o.toString()]; } } }
});
for (const name of ['GetOverlappedResult', 'GetOverlappedResultEx']) {
  Interceptor.attach(k.getExportByName(name), {
    onEnter(a) { this.o = a[1].toString(); this.n = a[2]; },
    onLeave(r) { const p = reads[this.o]; if (p && r.toInt32()) { const n = this.n.readU32(); if (n) send('out', p.readByteArray(n)); delete reads[this.o]; } }
  });
}
"""
CALLS = []
NOW = {'mode': 'HIRAGANA'}


def describe(kind, data):
    try:
        if kind == 'in':
            m = cp.Input(); m.ParseFromString(data)
            t = cp.Input.CommandType.Name(m.type)
            if m.type == cp.Input.SEND_COMMAND:
                c = m.command
                return ('in', 'COMMAND ' + cp.SessionCommand.CommandType.Name(c.type), c.text)
            if m.type in (cp.Input.SEND_KEY, cp.Input.TEST_SEND_KEY):
                key = m.key
                what = chr(key.key_code) if key.HasField('key_code') else cp.KeyEvent.SpecialKey.Name(key.special_key) if key.HasField('special_key') else ''
                extra = m.context.preceding_text[-30:] if m.HasField('context') else ''
                clip = m.context.clipboard_text if m.HasField('context') and m.context.HasField('clipboard_text') else ''
                return ('in', t + ' ' + what, 'before=' + extra + (' clip=' + clip if clip else ''))
            return ('in', t, '')
        o = cp.Output(); o.ParseFromString(data)
        parts = {}
        if o.HasField('mode'): NOW['mode'] = parts['mode'] = cp.CompositionMode.Name(o.mode)
        if o.HasField('preedit'): parts['pre'] = ''.join(s.value for s in o.preedit.segment)
        if o.HasField('candidate_window'): parts['cands'] = [c.value for c in o.candidate_window.candidate][:9]
        if o.HasField('result'): parts['result'] = o.result.value
        if o.HasField('callback'): parts['callback'] = cp.SessionCommand.CommandType.Name(o.callback.session_command.type)
        return ('out', json.dumps(parts, ensure_ascii=False), '') if parts else None
    except Exception as e:
        return (kind, 'unparsed %d' % len(data), str(e)[:40])


def on_message(message, data):
    if message.get('type') == 'send':
        d = describe(message['payload'], data)
        if d: CALLS.append(d)
    else:
        say('frida', message)


def attach(exe, mark):
    import frida
    out = ps("Get-CimInstance Win32_Process -Filter \"Name='%s'\" | ? { $_.CommandLine -notlike '*--type=*' %s} | %% { $_.ProcessId }"
             % (exe, "-and $_.CommandLine -like '*%s*' " % mark if mark else ''))
    pid = int(out.split()[0])
    s = frida.attach(pid).create_script(HOOK); s.on('message', on_message); s.load()
    say('hooked', exe, pid)


# ---- the page ----
CMD = {'seq': 0, 'do': ''}
STATE = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, body, kind):
        self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == '/cmd': self.send(json.dumps(CMD).encode(), 'application/json')
        else: self.send((HERE / 'page.html').read_bytes(), 'text/html; charset=utf-8')

    def do_POST(self):
        STATE.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send(b'{}', 'application/json')


def ask(do=''):
    CMD['do'] = do; CMD['seq'] += 1; end = time.time() + 5
    while STATE.get('seq') != CMD['seq']:
        if time.time() > end: raise RuntimeError('the page does not answer')
        time.sleep(0.01)
    return STATE['state']


def key(vk):
    _send(vk); time.sleep(0.02); _send(vk, True)


def act(a):
    if a == 'none': time.sleep(2); return
    if a == 'tab': key(0x09)
    elif a == 'enter': key(0x0D)
    elif a == 'henkan': key(0x1C)
    elif a == 'space': key(0x20)
    elif a == 'eisu': key(0xF0)
    else:
        for ch in a: tap(ch, 0.01); time.sleep(0.04)
    time.sleep(1.0)


def set_mode(mode):
    # the focus is in a text field and nothing is selected
    want = 'HIRAGANA' if mode == 'kana' else 'HALF_ASCII'
    if NOW['mode'] != want: key(0xF0); time.sleep(0.5)
    if mode == 'kana': lib.set_plain(False)        # 1.2.58: A -> 標準変換
    return NOW['mode'] == want


def press(x, y):
    move_abs(x, y); time.sleep(0.04); mouse(0x0002); time.sleep(0.04); mouse(0x0004)


def select(method, x0, x1, y):
    if method == 'drag':
        move_abs(x0, y); time.sleep(0.05); mouse(0x0002)
        for k in range(1, 9): move_abs(x0 + (x1 - x0) * k / 8, y); time.sleep(0.02)
        time.sleep(0.05); mouse(0x0004)
    else:
        press((x0 + x1) // 2, y); time.sleep(0.08); press((x0 + x1) // 2, y)


def cand_windows(): return [w[3] for w in windows() if w[2] == 'MozcCandidateWindow']


SHOTS = 0
def record(sid, word, marks, info, box):
    # marks: index in CALLS before the selection, the click, the key
    global SHOTS
    after_click = CALLS[marks[1]:]
    hits = []
    for d, name, extra in after_click:
        if word in name or word in extra and not extra.startswith('before='): hits.append(f'{d} {name} {extra}')
    for e in info['events']:
        if e[0] in ('compositionupdate', 'compositionend', 'beforeinput') and word in (e[1] or ''): hits.append('page ' + ' '.join(e))
    hits += info.get('grown', [])
    rev = [f'{n} {x}' for d, n, x in after_click if 'CONVERT_REVERSE' in n]
    say('TRY', sid, 'REPRO' if hits else 'no', 'sel', json.dumps(info['selected'], ensure_ascii=False), 'cands', len(info['cand']),
        'reverse-after-click', json.dumps(rev, ensure_ascii=False))
    calls = [f'{d} {n} {x}'.strip() for d, n, x in CALLS[marks[0]:] if not n.startswith('TEST_SEND') and n != 'NO_OPERATION']
    first = sid.endswith('#2')
    if LOOK and SHOTS < 30 and sid.endswith('#1'):
        SHOTS += 1; shot('look-' + sid.replace('/', '_').replace('#', '_'), box)
    if LOOK or hits or first or 'CONVERT_REVERSE' in ' '.join(calls):
        say('DETAIL', sid, json.dumps(dict(hits=hits, events=info['events'][-14:], calls=calls[-16:], after=info['after']), ensure_ascii=False))
    if hits and not LOOK and SHOTS < 30:
        SHOTS += 1; shot('repro-' + sid.replace('/', '_').replace('#', '_'), box)


# ---- Chrome and Edge ----
def browser():
    exe = {'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
           'edge': r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'}[APP]
    say('version', ps(f"(Get-Item '{exe}').VersionInfo.ProductVersion"))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    before = {x[0] for x in windows()}
    subprocess.Popen([exe, '--user-data-dir=' + str(W / 'profile'), '--no-first-run', '--no-default-browser-check',
                      '--disable-search-engine-choice-screen', '--disable-features=Translate,msEdgeSidebarV2',
                      'http://127.0.0.1:8765/' + ('?busy' if LOAD == 'busy' else '')])
    h = find(lambda w: w[2] == 'Chrome_WidgetWin_1' and w[0] not in before and 'select' in w[1], 60)[0]
    time.sleep(6); place(h, 0, 0, 1200, 850); focus(h); time.sleep(1)
    view = []

    def cb(c, _):
        n = ctypes.create_unicode_buffer(64); user32.GetClassNameW(c, n, 64)
        if n.value == 'Chrome_RenderWidgetHostHWND':
            r = wintypes.RECT(); user32.GetWindowRect(c, ctypes.byref(r)); view.append((r.left, r.top, r.right, r.bottom))
        return True
    user32.EnumChildWindows(h, EnumWindowsProc(cb), 0)
    vx, vy = view[0][:2]
    st = ask('reset'); R = st['rects']
    say('view', view[0], 'rects', R)
    attach(os.path.basename(exe), 'profile')

    def at(x, y): return (int(vx + x), int(vy + y))
    MARGIN = at(900, 560)
    BAR = (vx + 420, vy - 22)

    def span(t):
        if t in ('p', 'c'):
            r = R['w' + t]; return vx + r[0] + 1, vx + r[2] - 1, int(vy + (r[1] + r[3]) / 2)
        r = R[t]                    # border 1 + padding 4, then 20 px per letter
        x = vx + r[0] + 5 + 3 * 20
        return x + 1, x + 59, int(vy + r[1] + 1 + 2 + 15)

    def target_of_click(t, c):
        r = R[t]
        if c == 'same': return at(r[0] + 420, r[1] + 18)
        if c == 'other': return at(R['o'][0] + 300, R['o'][1] + 18)
        if c == 'margin': return MARGIN
        if c in ('button', 'nosel', 'tool', 'back'): return at(R[c][0] + 100, R[c][1] + 18)
        if c in ('onsel', 'near', 'right'):
            x0, x1, y = span(t)
            return ((x0 + x1) // 2 if c != 'near' else x1 + 6), y
        return BAR

    def omnibox():
        from pywinauto import Desktop
        try:
            w = Desktop(backend='uia').window(handle=h)
            for e in w.descendants(control_type='Edit'):
                if 'ddress' in e.window_text() or 'アドレス' in e.window_text(): return e.get_value()
        except Exception as ex:
            return 'unread ' + str(ex)[:40]

    def reset(mode):
        for _ in range(2): key(0x1B); time.sleep(0.03)
        press(*MARGIN); time.sleep(0.1)
        for _ in range(2): key(0x1B); time.sleep(0.03)
        ask('reset'); time.sleep(0.1)
        NOW.setdefault('mode', 'HIRAGANA')
        ok = True
        if mode == 'kana': lib.save_settings()      # next-word list on, both versions
        if NOW['mode'] != ('HIRAGANA' if mode == 'kana' else 'HALF_ASCII'):
            press(*target_of_click('i', 'other')); time.sleep(0.4); ok = set_mode(mode)
            press(*MARGIN); time.sleep(0.1); ask('reset')
        time.sleep(0.45)                        # over the double-click time
        return ok

    # a check that the two modes really are what they say
    for mode in ('kana', 'A'):
        got = reset(mode); press(*target_of_click('i', 'other')); time.sleep(0.5); CALLS.clear()
        tap('a'); time.sleep(0.8); s = ask()
        say('MODE', mode, got, NOW['mode'], 'typed a ->', repr(s['values']['o']), 'calls', CALLS[:6])
        shot('mode-' + mode, (0, 0, 1200, 850))

    def one(t, method, mode, pre, c, a, n, delay):
        sid = f'{APP}/{t}/{method}/{mode}/{pre}-{LOAD}/{c}/{a}#{n}'
        try:
            if not reset(mode): say('TRY', sid, 'ERROR mode', NOW['mode']); return
            m0 = len(CALLS)
            x0, x1, y = span(t)
            if pre == 'composing':          # something typed and not committed
                press(*target_of_click(t, 'other')); time.sleep(0.4)
                for ch in 'asita': tap(ch, 0.01); time.sleep(0.04)
                time.sleep(0.5)
            select(method, x0, x1, y); time.sleep(0.5)
            s = ask(); selected = s['isel'] if t == 'i' else s['tsel'] if t == 't' else s['page']
            if n == 2 and c == CLICKS[0] and a == ACTIONS[0]: shot('sel-' + f'{t}-{method}-{mode}-{pre}-{LOAD}', (0, 0, 1200, 850))
            if pre in ('henkan', 'space'):  # the selection converted again, then left
                key(0x1C if pre == 'henkan' else 0x20); time.sleep(1.0)
                s = ask()
            before = s['values']
            m1 = len(CALLS)
            xy = target_of_click(t, c)
            if c == 'right':
                move_abs(*xy); time.sleep(0.05); mouse(0x0008); time.sleep(0.04); mouse(0x0010); time.sleep(0.7)
                press(*MARGIN)
            else:
                press(*xy)
            time.sleep(1.0)
            left = cand_windows()
            offered = []
            for d, x, _ in CALLS[m1:]:
                if d == 'out' and '"cands"' in x: offered = json.loads(x)['cands']
                elif d == 'out': offered = []
            say('CLICK', sid, 'window left', len(left), 'offered', json.dumps(offered, ensure_ascii=False))
            if left and n == 1 and a == ACTIONS[0]: shot('left-' + sid.replace('/', '_').replace('#', '_'), (0, 0, 1200, 850))
            elif not left and n == 1 and a == ACTIONS[0]: shot('gone-' + sid.replace('/', '_').replace('#', '_'), (0, 0, 1200, 850))
            time.sleep(delay)
            m2 = len(CALLS)
            act(a)
            s = ask()
            grown = [f'field {k}: {v}' for k, v in s['values'].items() if v.count(WORDS[t]) > before[k].count(WORDS[t])]
            info = dict(selected=selected, cand=cand_windows(), events=s['log'], grown=grown,
                        after=dict(active=s['active'], page=s['page'], values={k: v for k, v in s['values'].items() if k != 'p'}))
            if c == 'bar':
                info['after']['bar'] = omnibox()
                if WORDS[t] in str(info['after']['bar']): grown.append('address bar: ' + info['after']['bar'])
            record(sid, WORDS[t], (m0, m1, m2), info, (0, 0, 1200, 850))
        except Exception as e:
            say('TRY', sid, 'ERROR', repr(e))
            focus(h); time.sleep(1)

    def teach():
        reset('kana')
        for t in TARGETS:
            for _ in range(3):
                press(*target_of_click(t, 'same')); time.sleep(0.6); ask('reset'); press(*target_of_click(t, 'same')); time.sleep(0.6)
                letters = {'i': 'mangekyouwomawasu', 't': 'kazamidoriwomiru', 'c': 'toudaimorininaru'}[t]
                for ch in letters: tap(ch, 0.01); time.sleep(0.05)
                time.sleep(1.2); key(0x0D); time.sleep(1.2); key(0x1B)
                say('TEACH', t, json.dumps(ask()['values'][t], ensure_ascii=False))
        press(*MARGIN); time.sleep(0.5); ask('reset')

    def value(t): return ask()['values'][t]

    def typing(t, c, n):
        sid = f'{APP}/{t}/typing/{c}#{n}'
        press(*target_of_click(t, 'same')); time.sleep(0.5); key(0x1B); time.sleep(0.1); key(0x1B); time.sleep(0.2)
        reset('kana'); press(*target_of_click(t, 'same')); time.sleep(0.6)
        before = value(t); m = len(CALLS)
        for ch in 'asitanoyotei': tap(ch, 0.01); time.sleep(0.05)
        time.sleep(1.2); typed = value(t)
        mc = len(CALLS)
        press(*target_of_click(t, c)); time.sleep(1.2)
        say('TYPING-CALLS', sid, json.dumps([f'{d} {x} {y}'.strip() for d, x, y in CALLS[mc:] if not x.startswith('TEST_SEND')], ensure_ascii=False))
        st = ask()
        say('TYPING-DETAIL', sid, 'active', st['active'], 'events', json.dumps(st['log'][-10:], ensure_ascii=False))
        left = len(cand_windows())
        if left: shot('typing-left-' + f'{t}-{c}-{n}', (0, 0, 1200, 850))
        time.sleep(2.0)
        say('TYPING-LATER', sid, 'window left', len(cand_windows()), 'value', json.dumps(value(t), ensure_ascii=False))
        say('TYPING', sid, 'window left', len(cand_windows()), 'while typing', json.dumps(typed.replace(before, '', 1) if before else typed, ensure_ascii=False),
            'after click', json.dumps(value(t), ensure_ascii=False), 'before', json.dumps(before, ensure_ascii=False))
        if n == 1: shot('typing-' + f'{t}-{c}', (0, 0, 1200, 850))
        if cand_windows():          # does it go when a field gets the focus again?
            press(*target_of_click(t, 'other')); time.sleep(1.2)
            say('TYPING-REFOCUS', sid, 'window left', len(cand_windows()), 'value', json.dumps(value(t), ensure_ascii=False))

    def committed(t, n):
        sid = f'{APP}/{t}/enter#{n}'
        reset('kana'); press(*target_of_click(t, 'same')); time.sleep(0.6)
        # the word alone: what was typed after it before is what is offered next
        letters = {'i': 'mangekyou', 't': 'kazamidori', 'c': 'toudaimori'}[t]
        m = len(CALLS)
        for ch in letters: tap(ch, 0.01); time.sleep(0.05)
        time.sleep(1.2); key(0x0D); time.sleep(1.6)
        offered = []
        for d, x, _ in CALLS[m:]:
            if d == 'out' and '"result"' in x: offered = json.loads(x).get('cands', [])
        say('ENTER', sid, 'windows', len(cand_windows()), 'offered', json.dumps(offered, ensure_ascii=False), 'value', json.dumps(value(t), ensure_ascii=False))
        if n == 1: shot('enter-' + t, (0, 0, 1200, 850))
        key(0x1B)

    teach()
    if PRES == ['flow']:
        for t in TARGETS:
            for n in (1, 2, 3): committed(t, n)
            for c in CLICKS:
                for n in (1, 2, 3): typing(t, c, n)
        return
    for t in TARGETS:
        for method in METHODS:
            for mode in MODES:
                for pre in PRES:
                    for c in CLICKS:
                        for a in ACTIONS:
                            for n, delay in enumerate(DELAYS, 1):
                                one(t, method, mode, pre, c, a, n, delay)


# ---- Notepad ----
def notepad():
    subprocess.Popen(['notepad.exe'])
    hw = find(lambda w: w[2] == 'Notepad', 30)[0]
    place(hw, 100, 80, 900, 400); focus(hw); edit = child_edit(hw)
    user32.PostMessageW(hw, 0x0050, 0, user32.LoadKeyboardLayoutW('00000411', 1)); time.sleep(1)
    r = wintypes.RECT(); user32.GetWindowRect(edit, ctypes.byref(r))
    attach('notepad.exe', '')

    def text():
        n = user32.SendMessageW(edit, 0x000E, 0, 0); b = ctypes.create_unicode_buffer(n + 2)
        user32.SendMessageW(edit, 0x000D, n + 1, b); return b.value

    def selected():
        a, b = wintypes.DWORD(), wintypes.DWORD()
        user32.SendMessageW(edit, 0x00B0, ctypes.byref(a), ctypes.byref(b)); return text()[a.value:b.value]

    def position(i):
        v = user32.SendMessageW(edit, 0x00D6, i, 0)      # EM_POSFROMCHAR
        p = wintypes.POINT(v & 0xFFFF, (v >> 16) & 0xFFFF); user32.ClientToScreen(edit, ctypes.byref(p)); return p.x, p.y

    for method in METHODS:
        for mode in MODES:
            for pre, c, a in [(p, c, a) for p in PRES for c in ('same', 'blank') for a in ACTIONS]:
                    for n, delay in enumerate(DELAYS, 1):
                        sid = f'notepad/n/{method}/{mode}/{pre}-{LOAD}/{c}/{a}#{n}'
                        for _ in range(3): key(0x1B); time.sleep(0.03)
                        user32.SendMessageW(edit, 0x000C, 0, ctypes.c_wchar_p('これは万華鏡です。\r\n')); time.sleep(0.45)
                        set_mode(mode); m0 = len(CALLS)
                        x0, y = position(3); x1, _ = position(6)
                        select(method, x0 + 1, x1 - 1, y + 8); time.sleep(0.5)
                        sel = selected()
                        if pre in ('henkan', 'space'): key(0x1C if pre == 'henkan' else 0x20); time.sleep(1.0)
                        before = text(); m1 = len(CALLS)
                        press(*((r.left + 500, y + 8) if c == 'same' else (r.left + 300, r.top + 200))); time.sleep(delay)
                        m2 = len(CALLS); act(a)
                        now = text()
                        grown = ['field: ' + now] if now.count(WORDS['n']) > before.count(WORDS['n']) else []
                        record(sid, WORDS['n'], (m0, m1, m2), dict(selected=sel, cand=cand_windows(), events=[], grown=grown, after=dict(text=now)), (100, 80, 1000, 480))


set_resolution(1920, 1080); time.sleep(3)
install()
import lib
say('screen', screen_size())
if APP == 'notepad': notepad()
else: browser()
say('DONE')
