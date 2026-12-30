"""plain.py WORKDIR PART: standard conversion left on by Caps Lock, and what an
update does about it. PART = capslock | liveoff | menu. x.msi is installed
first; if w/new.msi differs from it (VER=old), it is put over it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'round6'))
from lib import *  # noqa
import lib, hashlib
PART = sys.argv[2]
NEW = W / 'new.msi'
UPGRADE = NEW.exists() and hashlib.sha256(NEW.read_bytes()).digest() != hashlib.sha256((W / 'x.msi').read_bytes()).digest()
start()
a = None


def open_notepad():
    global a
    a = lib.notepad(); lib.hook(a.pid)


def settings():
    c = config()
    d = dict(plain=c.run_with_you_plain_mode, live=c.use_live_conversion)
    if 'run_with_you_plain_mode_updated' in c.DESCRIPTOR.fields_by_name:
        d['updated'] = c.run_with_you_plain_mode_updated
    return d


def windows_of_ime():
    return [w[2] for w in windows() if w[2].startswith(('Mozc', 'Sakiyomi'))]


def kyouha(tag):
    """きょうは, a second's wait: what the field holds and what is offered."""
    a.front(); esc(); a.set(); CALLS.clear()
    letters('kyouha'); time.sleep(1.5)
    text = a.text()
    cands = ([json.loads(c[1]).get('cands') for c in CALLS if c[0] == 'out' and 'cands' in c[1]] or [None])[-1]
    shot(f'{tag}-{VER}-{PART}', (60, 60, 940, 560))
    say('R', tag, J(dict(text=text, cands=cands, windows=windows_of_ime(), mode=NOW['mode'], **settings())))
    esc(); a.set(); time.sleep(0.3)
    return text


def eisu(n, tag):
    a.front(); esc(); a.set(); time.sleep(0.3)
    for k in range(n):
        key(EISU, 0.9)
    shot(f'{tag}-{VER}-{PART}', (0, 0, 1920, 1080))
    say('EISU', tag, n, J(dict(mode=NOW['mode'], **settings())))


def restart(tag):
    """What a restart of the server or signing in again does: the settings are read again."""
    a.close()
    ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(2)
    ipc(cp.Input(type=cp.Input.SHUTDOWN)); time.sleep(3)
    ps("Get-Process mozc_server,mozc_renderer,*_broker -ErrorAction SilentlyContinue | Stop-Process -Force"); time.sleep(2)
    subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
    open_notepad()
    say('RESTART', tag, J(settings()))


def upgrade():
    a.close()
    r = run('msiexec', '/i', str(NEW), '/qn', '/norestart'); time.sleep(20)
    say('msiexec', r.returncode, 'VERSION after', ps(f"(Get-Item '{lib.DIR}\\mozc_server.exe').VersionInfo.FileVersion"))
    subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
    open_notepad()


def menu(tag):
    """標準変換 in the あ menu of the taskbar."""
    from pywinauto import Desktop
    a.front(); esc()
    before = settings()['plain']
    how = 'menu'
    try:
        tray = Desktop(backend='uia').window(class_name='Shell_TrayWnd')
        found = [(e.window_text(), e.rectangle()) for e in tray.descendants() if e.window_text()]
        say('TRAY', J([n[:60] for n, _ in found]))
        icons = [r for n, r in found if 'IME' in n or 'mode' in n.lower() or n.strip().startswith(('あ', 'A '))]
        r = icons[0]
        move_abs((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(0.5)
        mouse(0x0008); time.sleep(0.1); mouse(0x0010); time.sleep(2)
        shot(f'menu-{tag}-{VER}-{PART}', (900, 300, 1920, 1080))
        items = []
        for w in windows():
            if w[2] == '#32768':
                items += Desktop(backend='uia').window(handle=w[0]).descendants(control_type='MenuItem')
        say('MENU', J([i.window_text() for i in items]))
        it = [i for i in items if '標準変換' in i.window_text()][0]
        r = it.rectangle()
        click((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(2.5)
    except Exception as e:
        say('MENU failed', repr(e)[:200])
    if settings()['plain'] == before:
        how = 'tool (the command the menu runs)'
        key(0x1B, 0.3)
        subprocess.Popen([str(lib.DIR / 'mozc_tool.exe'), '--mode=plain_mode_toggle']); time.sleep(4)
    shot(f'notice-{tag}-{VER}-{PART}', (1200, 600, 1920, 1080))
    say('CHOSE', tag, how, J(settings()))
    time.sleep(5)


def chose_and_restart():
    menu('on'); kyouha('menu-on')
    restart('after-on'); kyouha('menu-on-restarted')
    restart('after-on-2'); kyouha('menu-on-restarted-2')
    menu('off'); kyouha('menu-off')
    restart('after-off'); kyouha('menu-off-restarted')


open_notepad()
say('R', 'installed', J(settings()))
if PART == 'capslock':
    kyouha('1-before')
    eisu(2, '1-two-presses'); kyouha('1-standard')
    eisu(1, '2-one-more'); kyouha('2-back')
    eisu(2, '3-standard-again'); kyouha('3-standard-again')
    if UPGRADE:
        upgrade(); kyouha('3-updated')
        restart('updated'); kyouha('3-updated-restarted')
        eisu(2, '3-new-two-presses'); kyouha('3-new-after-presses')
        a.front(); esc()
        if NOW['mode'] == 'HALF_ASCII': key(EISU, 0.8)
        chose_and_restart()
elif PART == 'liveoff':
    c = config(); c.use_live_conversion = False
    i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); ipc(i); time.sleep(1)
    kyouha('5-liveoff')
    if UPGRADE:
        upgrade(); kyouha('5-liveoff-updated')
        restart('updated'); kyouha('5-liveoff-updated-restarted')
else:
    chose_and_restart()
say('DONE plain')
