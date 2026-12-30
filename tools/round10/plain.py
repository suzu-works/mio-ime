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
