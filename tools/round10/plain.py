"""plain.py WORKDIR PART. x.msi is installed first; VER=old: then w/new.msi over it.
upgrade: standard conversion from Caps Lock, then the update with Notepad left open.
liveoff / liveoff-plain: settings the person changed, across the update.
menu: the menu of the installed build."""
from ten import *  # noqa
import ten
PART = sys.argv[2]
NEW = W / 'new.msi'
UP = VER == 'old' and NEW.exists()
start()
open_notepad()
say('R', 'installed', J(settings()))


def letter():
    """What one a typed now shows while composing."""
    ten.a.set(); CALLS.clear(); tap('a'); time.sleep(0.9); r = [shown(), NOW['mode']]; tap('enter'); time.sleep(0.5); esc(); ten.a.set(); time.sleep(0.2)
    return r


def eisu_walk(tag):
    """Ten presses with nothing typed, a letter tried after each."""
    ten.a.front(); esc(); ten.a.set()
    if letter()[0] != 'あ': key(EISU, 0.8)
    say('R', tag + '-start', J(dict(letter=letter())))
    seq = []
    for i in range(1, 11):
        key(EISU, 0.8); seq.append(letter()[0])
    say('R', tag + '-eisu10-probed', J(dict(letters=seq, **settings())))
    kyouha(tag + '-after10')
    ten.a.front(); esc(); ten.a.set()
    for i in range(10): key(EISU, 0.35)
    kyouha(tag + '-after10-fast')
    ten.a.front(); esc(); ten.a.set(); key(EISU, 0.8); one = letter()[0]
    key(HENKAN, 0.8); two = letter()[0]
    key(HENKAN, 0.8); three = letter()[0]
    say('R', tag + '-henkan', J(dict(after_eisu=one, then_henkan=two, henkan_again=three, **settings())))


def all_items(tag):
    for n in ITEMS:
        try: press_item(tag, n)
        except Exception as e: say('R', f'item-{tag}-{n}', J(dict(error=repr(e)[:150]))); key(0x1B, 0.5)


if PART == 'upgrade':
    teach(); kyouha('before', True); gray('before', True)
    ten.a.front(); esc(); ten.a.set()
    key(EISU, 0.9); key(EISU, 0.9)
    kyouha('standard', True); gray('standard', True)
    if UP:
        upgrade(NEW)
        first = kyouha('updated-app-left-open', True)
        if first in ('', 'kyouha'):
            subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12); kyouha('updated-app-left-open-2', True)
        gray('updated-app-left-open', True)
        try:
            names = look_menu('old-dll')
            for n in (1, 2): press_item(f'old-dll{n}', '標準変換'); kyouha(f'after-old-item{n}', True)
        except Exception as e:
            say('R', 'old-dll-menu', J(dict(error=repr(e)[:150])))
        all_items('old-dll')
        say('EVENTS', J(events()))
        ten.a.close(); open_notepad(); kyouha('reopened', True); gray('reopened', True)
        eisu_walk('reopened')
        look_menu('new-after-update')
        all_items('after-update')
        ten.a.close()
        ipc(cp.Input(type=cp.Input.SHUTDOWN)); time.sleep(3)
        ps("Get-Process mozc_server,mozc_renderer,*_broker -ErrorAction SilentlyContinue | Stop-Process -Force"); time.sleep(2)
        subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
        open_notepad(); kyouha('server-restarted', True); gray('server-restarted')
elif PART == 'keys':
    eisu_walk('fresh')
elif PART.startswith('shelfdiag'):
    # The runner's programs are elevated, and an elevated program never starts
    # the shelf itself. So: the same again from an ordinary (medium) Notepad.
    def panel_seen():
        seen = []
        for k in range(8):
            time.sleep(0.5); p = S.panel(); seen.append(bool(p) and bool(user32.IsWindowVisible(p[0])))
        return seen

    def press_shelf(tag):
        ten.a.front(); items, _ = open_menu()
        click(*[x for x in items if x[0] == 'コピー棚'][0][1])
        say('R', tag, J(dict(panel=panel_seen(), handle=S.handle() is not None, procs=procs())))
        S.shot_shelf(tag); S.away(); key(0x1B, 0.3)

    def start_medium(exe):
        """This process's own token, lowered to medium integrity."""
        k = ctypes.WinDLL('kernel32', use_last_error=True); adv = ctypes.WinDLL('advapi32', use_last_error=True)
        k.GetCurrentProcess.restype = wintypes.HANDLE
        t = wintypes.HANDLE(); n = wintypes.HANDLE()
        adv.OpenProcessToken(wintypes.HANDLE(k.GetCurrentProcess()), 0xF01FF, ctypes.byref(t))
        adv.DuplicateTokenEx(t, 0x02000000, None, 2, 1, ctypes.byref(n))
        sid = ctypes.c_void_p(); adv.ConvertStringSidToSidW('S-1-16-8192', ctypes.byref(sid))

        class LABEL(ctypes.Structure): _fields_ = [('sid', ctypes.c_void_p), ('attributes', wintypes.DWORD)]
        class SI(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('r', wintypes.LPWSTR), ('desktop', wintypes.LPWSTR), ('title', wintypes.LPWSTR),
                        ('n', wintypes.DWORD * 8), ('show', wintypes.WORD), ('cb2', wintypes.WORD), ('p', ctypes.c_void_p), ('h', wintypes.HANDLE * 3)]
        class PI(ctypes.Structure): _fields_ = [('hp', wintypes.HANDLE), ('ht', wintypes.HANDLE), ('pid', wintypes.DWORD), ('tid', wintypes.DWORD)]
        lab = LABEL(sid.value, 0x20)
        a1 = adv.SetTokenInformation(n, 25, ctypes.byref(lab), ctypes.sizeof(lab) + 12)
        si = SI(); si.cb = ctypes.sizeof(si); pi = PI()
        a2 = adv.CreateProcessAsUserW(n, exe, None, None, None, False, 0, None, None, ctypes.byref(si), ctypes.byref(pi))
        e = ctypes.get_last_error()
        if not a2: a2 = adv.CreateProcessWithTokenW(n, 0, exe, None, 0, None, None, ctypes.byref(si), ctypes.byref(pi))
        say('start medium', bool(a1), bool(a2), e)

    def medium_notepad():
        before = {w[0] for w in windows()}
        start_medium(r'C:\Windows\System32\notepad.exe')
        h = find(lambda w: w[2] == 'Notepad' and w[0] not in before, 30)[0]
        place(h, 100, 420, 800, 300); focus(h); e = child_edit(h)
        ten.a = lib.App(h, e, lib.pid_of(h)); ten.a.front(); lib.japanese(h, e)

    def integrity(pid):
        k = ctypes.WinDLL('kernel32'); adv = ctypes.WinDLL('advapi32')
        k.OpenProcess.restype = wintypes.HANDLE
        ph = wintypes.HANDLE(k.OpenProcess(0x1000, False, pid)); t = wintypes.HANDLE(); n = wintypes.DWORD()
        adv.OpenProcessToken(ph, 8, ctypes.byref(t))
        b = ctypes.create_string_buffer(256); adv.GetTokenInformation(t, 25, b, 256, ctypes.byref(n))
        sid = ctypes.c_void_p.from_buffer(b).value
        adv.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte); adv.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
        adv.GetSidSubAuthority.restype = ctypes.POINTER(wintypes.DWORD); adv.GetSidSubAuthority.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        return hex(adv.GetSidSubAuthority(sid, adv.GetSidSubAuthorityCount(sid)[0] - 1)[0])

    S.ensure(); S.copy('card-before-update'); S.away(); time.sleep(3)
    say('R', 'before', J(dict(handle=S.handle() is not None, elevated_notepad=integrity(ten.a.pid))))
    if UP:
        upgrade(NEW)
    else:
        S.stop()
    time.sleep(5)
    say('R', 'stopped', J(dict(handle=S.handle() is not None, files=sorted(p.name for p in lib.DIR.glob('mozc_broker*')), procs=procs())))
    open_notepad()
    press_shelf('elevated-menu')
    ten.a.close()
    medium_notepad()
    say('R', 'medium', J(dict(integrity=integrity(ten.a.pid), handle=S.handle() is not None)))
    letters('kyouha'); time.sleep(3); esc()
    say('R', 'medium-after-typing', J(dict(handle=S.handle() is not None, procs=procs())))
    if S.handle() is not None:
        S.stop(); time.sleep(65)
    press_shelf('medium-menu')
elif PART.startswith('shelf'):
    # the shelf is running, as after signing in, when the update comes
    S.ensure(); S.copy('card-before-update'); S.away(); time.sleep(3)
    say('R', 'shelf-before-update', J(dict(handle=S.handle() is not None, procs=procs())))
    if UP:
        if PART == 'shelf-closed-app': ten.a.close()
        upgrade(NEW)
        if PART == 'shelf-closed-app': open_notepad()
    time.sleep(5)
    say('R', 'shelf-after-update', J(dict(handle=S.handle() is not None, procs=procs())))
    for n in (1, 2, 3):
        ten.a.front(); items, _ = open_menu()
        click(*[x for x in items if x[0] == 'コピー棚'][0][1]); seen = []
        for k in range(6):
            time.sleep(0.5); seen.append(bool(S.panel()) and bool(user32.IsWindowVisible(S.panel()[0])))
        say('R', f'shelf-menu#{n}', J(dict(panel=seen, handle=S.handle() is not None, procs=procs(), cards=None)))
        S.shot_shelf(f'shelf-menu-{PART}-{n}'); S.away(); key(0x1B, 0.3); time.sleep(8)
    ps("Set-Clipboard -Value 'card-after-update'"); time.sleep(3)
    say('R', 'shelf-new-copy', J(dict(panel=bool(S.panel()), handle=S.handle() is not None))); S.shot_shelf(f'shelf-newcopy-{PART}')
elif PART.startswith('liveoff'):
    set_config(use_live_conversion=False, run_with_you_inline_accept_key=2, run_with_you_copy_shelf_seconds=0,
               run_with_you_copy_shelf_click_only=True, run_with_you_copy_shelf_stay_closed=True, run_with_you_typing_history=True,
               run_with_you_typing_history_minutes=4320, run_with_you_typing_history_exclude_apps='keepass.exe',
               run_with_you_monthly_recap=False, windows_mode_indicator_theme=1, candidate_window_color_theme=2,
               candidate_window_font_name='Meiryo', space_character_form=1, run_with_you_number_comma=False)
    teach(); kyouha('liveoff', True)
    if PART == 'liveoff-plain':
        ten.a.front(); esc(); ten.a.set(); key(EISU, 0.9); key(EISU, 0.9); kyouha('liveoff-standard', True)

    def fields():
        c = config_pb2.Config(); c.ParseFromString((PROFILE / 'config1.db').read_bytes())
        return {f.name: str(v) for f, v in c.ListFields()}
    before = fields()
    if UP:
        ten.a.close(); upgrade(NEW)
        subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
        open_notepad(); kyouha('liveoff-updated', True); gray('liveoff-updated')
        set_config()     # saved once by the new server
        after = fields()
        say('R', 'config-differs', J({k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}))
        now = {f.name: str(v) for f, v in config().ListFields()}
        say('R', 'config-server-differs', J({k: (before.get(k), now.get(k)) for k in set(before) | set(now) if before.get(k) != now.get(k)}))
else:
    look_menu('installed')
    all_items('installed')
    kyouha('menu-end')
say('EVENTS', J(events()))
say('DONE plain')
