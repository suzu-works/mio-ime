"""Shared parts of the sixth round: install one installer (w/x.msi), type into
real windows, ask the server for its settings, and read from the application
(frida) what the text service sent and got back."""
import ctypes, glob, hashlib, json, os, pathlib, subprocess, sys, time
from ctypes import wintypes
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'chrome_select'))
from winput import *  # noqa
from winput import _send
W = pathlib.Path(sys.argv[1]).resolve()
VER = os.environ['VER']                      # old = 1.2.58, new = the next one
sys.path.insert(0, str(W / 'pb'))
from protocol import commands_pb2 as cp
LOW = pathlib.Path(os.environ['USERPROFILE']) / 'AppData/LocalLow'
PROFILE = LOW / 'Mozc'
MS_TIP = '0411:{03B5835F-F03C-411B-9CE2-AA23E1171E36}{A76C93D9-5523-4E90-AAFA-4DB112F9AC76}'
BROKER = DIR = None
EISU, HENKAN = 0xF0, 0x1C


def run(*a): return subprocess.run(a, capture_output=True, timeout=600)
def ps(c):
    r = run('powershell', '-NoProfile', '-Command', c); return (r.stdout + r.stderr).decode('mbcs', 'replace').strip()
def J(x): return json.dumps(x, ensure_ascii=False)


def install():
    global BROKER, DIR
    before = {(t[0], t[1]) for t in tips()}
    r = run('msiexec', '/i', str(W / 'x.msi'), '/qn', '/norestart')
    clsid, prof, _ = [t for t in tips() if (t[0], t[1]) not in before][0]
    install_tip(clsid, prof)
    tip = f'0411:{clsid}{prof}'
    ps("$l = New-WinUserLanguageList ja-JP; $l[0].InputMethodTips.Clear(); "
       f"$l[0].InputMethodTips.Add('{tip}'); $l[0].InputMethodTips.Add('{MS_TIP}'); "
       f"$l.Add('en-US'); Set-WinUserLanguageList $l -Force; Set-WinDefaultInputMethodOverride -InputTip '{tip}'")
    BROKER = [p for b in (r'C:\Program Files', r'C:\Program Files (x86)') for p in glob.glob(b + r'\*\*_broker.exe')][0]
    DIR = pathlib.Path(BROKER).parent
    say('VERSION', VER, 'msiexec', r.returncode,
        ps(f"(Get-Item '{DIR}\\mozc_server.exe').VersionInfo.FileVersion"),
        ps(f"(Get-Item '{BROKER}').VersionInfo.ProductVersion"))
    for f in ('mozc_server.exe', 'mozc_tool.exe'):
        say('VERSION file', f, hashlib.sha256((DIR / f).read_bytes()).hexdigest()[:16])
    PROFILE.mkdir(parents=True, exist_ok=True); (PROFILE / 'welcome_shown.txt').write_text('1')
    subprocess.Popen([BROKER, '--mode=prelaunch_processes']); time.sleep(12)


# ---- the server, asked directly (settings only) ----
k32 = ctypes.WinDLL('kernel32', use_last_error=True); k32.CreateFileW.restype = wintypes.HANDLE


def ipc(msg):
    pipe = '\\\\.\\pipe\\' + [x for x in os.listdir('\\\\.\\pipe\\') if x.endswith('.session')][0]
    data = msg.SerializeToString()
    for _ in range(300):
        h = k32.CreateFileW(pipe, 0xC0000000, 0, None, 3, 0, None)
        if h not in (None, wintypes.HANDLE(-1).value): break
        time.sleep(0.01)
    else: raise OSError(ctypes.get_last_error())
    h = wintypes.HANDLE(h); m = wintypes.DWORD(2); k32.SetNamedPipeHandleState(h, ctypes.byref(m), None, None)
    n = wintypes.DWORD(); k32.WriteFile(h, data, len(data), ctypes.byref(n), None)
    out, buf = b'', ctypes.create_string_buffer(1 << 20)
    while True:
        r = k32.ReadFile(h, buf, 1 << 20, ctypes.byref(n), None); e = ctypes.get_last_error()
        out += buf.raw[:n.value]
        if r or e != 234: break
    k32.CloseHandle(h)
    o = cp.Output(); o.ParseFromString(out); return o


def config():
    return ipc(cp.Input(type=cp.Input.GET_CONFIG)).config


def plain(): return config().run_with_you_plain_mode


def set_plain(v):
    c = config()
    if c.run_with_you_plain_mode == v: return
    c.run_with_you_plain_mode = v
    i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); ipc(i); time.sleep(0.6)


def save_settings():
    """What saving the settings does. It also turns the next-word list back on:
    every application that starts sends SET_REQUEST, which turns it off."""
    set_plain(True); set_plain(False)


# ---- what an application sends and gets (frida) ----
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
NOW = {'mode': None}


def describe(kind, data):
    try:
        if kind == 'in':
            m = cp.Input(); m.ParseFromString(data)
            t = cp.Input.CommandType.Name(m.type)
            if m.type == cp.Input.SEND_COMMAND:
                return ('in', 'COMMAND ' + cp.SessionCommand.CommandType.Name(m.command.type), m.command.text)
            clip = m.context.clipboard_text if m.HasField('context') and m.context.HasField('clipboard_text') else ''
            if m.type in (cp.Input.SEND_KEY, cp.Input.TEST_SEND_KEY):
                return ('in', t, 'clip=' + clip if clip else '')
            return ('in', t, '')
        o = cp.Output(); o.ParseFromString(data)
        parts = {}
        if o.HasField('mode'): NOW['mode'] = parts['mode'] = cp.CompositionMode.Name(o.mode)
        if o.HasField('preedit'): parts['pre'] = ''.join(s.value for s in o.preedit.segment)
        if o.HasField('candidate_window'): parts['cands'] = [c.value for c in o.candidate_window.candidate][:9]
        if o.HasField('result'): parts['result'] = o.result.value
        return ('out', J(parts), '') if parts else None
    except Exception as e:
        return (kind, 'unparsed', str(e)[:40])


def hook(pid):
    import frida

    def on_message(message, data):
        if message.get('type') == 'send':
            d = describe(message['payload'], data)
            if d: CALLS.append(d)
        else: say('frida', message)
    s = frida.attach(pid).create_script(HOOK); s.on('message', on_message); s.load()
    return s


# ---- windows that are typed into ----
class App:
    def __init__(self, hw, edit, pid): self.hw, self.edit, self.pid = hw, edit, pid

    def text(self):
        n = user32.SendMessageW(self.edit, 0x000E, 0, 0); b = ctypes.create_unicode_buffer(n + 2)
        user32.SendMessageW(self.edit, 0x000D, n + 1, b); return b.value.replace('\r\n', '')

    def set(self, s=''): user32.SendMessageW(self.edit, 0x000C, 0, ctypes.c_wchar_p(s)); time.sleep(0.1)

    def front(self):
        focus(self.hw); time.sleep(0.4)
        r = wintypes.RECT(); user32.GetWindowRect(self.edit, ctypes.byref(r))
        click(r.left + 150, r.bottom - 25); time.sleep(0.6)     # over the double-click time

    def close(self): run('taskkill', '/f', '/pid', str(self.pid)); time.sleep(1)


def pid_of(h):
    p = wintypes.DWORD(); user32.GetWindowThreadProcessId(h, ctypes.byref(p)); return p.value


def japanese(h, edit):
    user32.PostMessageW(h, 0x0050, 0, user32.LoadKeyboardLayoutW('00000411', 1)); time.sleep(0.8)
    say('ime open', ime_open(edit, True))


def notepad(x=100, y=80):
    before = {w[0] for w in windows()}
    subprocess.Popen(['notepad.exe'])
    h = find(lambda w: w[2] == 'Notepad' and w[0] not in before, 30)[0]
    place(h, x, y, 800, 300); focus(h); e = child_edit(h)
    a = App(h, e, pid_of(h)); a.front(); japanese(h, e); return a


FORM = r"""
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object Windows.Forms.Form; $f.Text = 'r6other'; $f.StartPosition = 'Manual'
$f.Location = New-Object Drawing.Point(100, 420); $f.Size = New-Object Drawing.Size(800, 300)
$t = New-Object Windows.Forms.TextBox; $t.Multiline = $true; $t.Dock = 'Fill'
$t.Font = New-Object Drawing.Font('Yu Gothic UI', 14); $f.Controls.Add($t)
[Windows.Forms.Application]::Run($f)
"""


def other_app():
    """A second application (powershell.exe with a text box)."""
    p = W / 'form.ps1'; p.write_text(FORM, 'utf-8')
    before = {w[0] for w in windows()}
    subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(p)])
    h = find(lambda w: w[1] == 'r6other' and w[0] not in before, 40)[0]
    time.sleep(2)
    kids = []

    def cb(c, _):
        n = ctypes.create_unicode_buffer(128); user32.GetClassNameW(c, n, 128)
        if '.EDIT.' in n.value.upper(): kids.append(c)
        return True
    user32.EnumChildWindows(h, EnumWindowsProc(cb), 0)
    a = App(h, kids[0], pid_of(h)); a.front(); japanese(h, a.edit); return a


def key(vk, wait=0.0):
    _send(vk); time.sleep(0.03); _send(vk, True); time.sleep(wait)


NAMES = {'-': 'minus', '.': 'period', ',': 'comma'}
def letters(s):
    for ch in s: tap(NAMES.get(ch, ch), 0.01); time.sleep(0.06)


def esc():
    for _ in range(3): tap('esc'); time.sleep(0.05)


def cand_windows(): return [w[3] for w in windows() if w[2] == 'MozcCandidateWindow']


def start():
    for h, title, cls, _ in windows():
        if cls not in ('Shell_TrayWnd', 'Progman', 'WorkerW') and title: user32.ShowWindow(h, 6)
    set_resolution(1920, 1080); time.sleep(3)
    install()
