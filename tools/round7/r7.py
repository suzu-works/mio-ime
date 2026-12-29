"""Seventh round, shared: the test page in Chrome, Edge or Electron, keys and
clicks, and what the text service sent (frida)."""
import http.server, json, os, pathlib, subprocess, sys, threading, time, ctypes
from ctypes import wintypes
R7 = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(R7.parent / 'round6'))
from lib import *  # noqa
import lib
from winput import _send
# the server's own record of the field's flags, in the calls read with frida
_describe = lib.describe


def describe(kind, data):
    d = _describe(kind, data)
    if kind == 'in' and d and d[1] != 'unparsed':
        m = cp.Input(); m.ParseFromString(data)
        if m.type in (cp.Input.SEND_KEY, cp.Input.SEND_COMMAND):
            d = (d[0], d[1], d[2] + (' private' if m.context.is_private_input else '') + (' ctx' if m.HasField('context') else ' noctx'))
    return d


lib.describe = describe
CMD = {'seq': 0, 'do': ''}
STATE = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, body, kind):
        self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == '/cmd': self.send(json.dumps(CMD).encode(), 'application/json')
        else: self.send((R7 / 'page.html').read_bytes(), 'text/html; charset=utf-8')

    def do_POST(self):
        STATE.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send(b'{}', 'application/json')


def serve():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(do=''):
    CMD['do'] = do; CMD['seq'] += 1; end = time.time() + 6
    while STATE.get('seq') != CMD['seq']:
        if time.time() > end: raise RuntimeError('the page does not answer')
        time.sleep(0.01)
    return STATE['state']


EXE = {'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
       'edge': r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'}


class Page:
    def __init__(self, app, private=False):
        self.app = app
        exe = str(W / 'el/node_modules/electron/dist/electron.exe') if app == 'electron' else EXE[app]
        say('version', app, ps(f"(Get-Item '{exe}').VersionInfo.ProductVersion"), 'private' if private else '')
        before = {x[0] for x in windows()}
        if app == 'electron':
            args = [exe, str(W / 'el')]
        else:
            args = [exe, '--user-data-dir=' + str(W / ('profile-' + app + ('-p' if private else ''))), '--no-first-run',
                    '--no-default-browser-check', '--disable-search-engine-choice-screen', '--disable-features=Translate,msEdgeSidebarV2']
            if private: args.append('--incognito' if app == 'chrome' else '--inprivate')
            args.append('http://127.0.0.1:8765/')
        self.proc = subprocess.Popen(args)
        self.h = find(lambda w: w[2] == 'Chrome_WidgetWin_1' and w[0] not in before and 'leave' in w[1], 90)[0]
        time.sleep(6); place(self.h, 0, 0, 1200, 900); focus(self.h); time.sleep(1.5)
        view = []

        def cb(c, _):
            n = ctypes.create_unicode_buffer(64); user32.GetClassNameW(c, n, 64)
            if n.value == 'Chrome_RenderWidgetHostHWND':
                r = wintypes.RECT(); user32.GetWindowRect(c, ctypes.byref(r)); view.append((r.left, r.top, r.right, r.bottom))
            return True
        user32.EnumChildWindows(self.h, EnumWindowsProc(cb), 0)
        self.vx, self.vy = view[0][:2] if view else (8, 31)
        self.R = ask('reset')['rects']
        say('view', view[:1], 'title', [w[1] for w in windows() if w[0] == self.h])
        pid = wintypes.DWORD(); user32.GetWindowThreadProcessId(self.h, ctypes.byref(pid))
        lib.hook(pid.value)
        self.ime_on()

    def ime_on(self):
        """A new browser starts with the input method off."""
        for n in range(4):
            focus(self.h); press(*self.end_of('i')); time.sleep(0.8); CALLS.clear()
            tap('a'); time.sleep(1.0); v = ask()['values']['i']
            on = v != 'a' and shown() != ''
            say('IME', n, 'on' if on else 'off', repr(v))
            key(0x1B, 0.1); key(0x1B, 0.1); ask('reset'); time.sleep(0.3)
            if on: return
            press(*self.end_of('i')); time.sleep(0.5); key(0x19, 0.8)
        raise RuntimeError('the input method does not come on')

    def at(self, x, y): return (int(self.vx + x), int(self.vy + y))

    def end_of(self, f):
        """A point in field f behind its text."""
        r = self.R[f]
        if f == 'fr': return self.at(r[0] + 450, r[1] + 26)
        return self.at(r[2] - 20, r[3] - 10)

    def margin(self): return self.at(900, 680)
    def address(self): return (self.vx + 420, self.vy - 22)

    def close(self):
        ps(f"Stop-Process -Id {self.proc.pid} -Force -ErrorAction SilentlyContinue")
        user32.PostMessageW(self.h, 0x0010, 0, 0); time.sleep(3)


def press(x, y):
    move_abs(x, y); time.sleep(0.04); mouse(0x0002); time.sleep(0.04); mouse(0x0004)


def key(vk, wait=0.0):
    _send(vk); time.sleep(0.02); _send(vk, True); time.sleep(wait)


def typ(s, gap=0.05):
    for ch in s: tap(ch, 0.01); time.sleep(gap)


def shown():
    """The preedit the application was last told to show."""
    for d, n, x in reversed(CALLS):
        if d == 'out' and ('"pre"' in n or '"result"' in n):
            return json.loads(n).get('pre', '')
    return ''


def calls(since):
    return [f'{d} {n} {x}'.strip() for d, n, x in CALLS[since:] if not n.startswith('TEST_SEND') and n != 'NO_OPERATION']


def set_live(v):
    c = config(); c.use_live_conversion = v
    i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(0.8)


def cands(): return [w[3] for w in windows() if w[2] == 'MozcCandidateWindow']
