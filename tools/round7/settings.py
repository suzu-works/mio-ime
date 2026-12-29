"""The settings window: initial values keep the typing history and the list of
apps not to record; learned next words stay deleted; with live conversion off
the correction items cannot be pressed."""
import ctypes.wintypes
from r7 import *  # noqa
from pywinauto import Desktop
lib.start()
a = lib.notepad(1000, 80); lib.hook(a.pid)


class BLOB(ctypes.Structure):
    _fields_ = [('n', ctypes.wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_ubyte))]


def unseal(path):
    if not path.exists(): return None
    data = path.read_bytes()
    raw = (ctypes.c_ubyte * (len(data) - 5)).from_buffer_copy(data[5:])
    x, b = BLOB(len(data) - 5, raw), BLOB()
    ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(x), None, None, None, None, 1, ctypes.byref(b))
    return ctypes.string_at(b.p, b.n).decode('utf-8', 'replace')


def put(**kw):
    c = config()
    for k, v in kw.items(): setattr(c, k, v)
    i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)


def commit(keys, spaces=0):
    a.front(); esc(); a.set(); typ(keys); time.sleep(0.9)
    for _ in range(spaces): key(0x20, 0.5)
    key(0x0D, 0.7); a.set(); time.sleep(0.2)


def conf():
    c = config()
    return dict(history=c.run_with_you_typing_history, minutes=c.run_with_you_typing_history_minutes,
                exclude=c.run_with_you_typing_history_exclude_apps, live=c.use_live_conversion, recap=c.run_with_you_monthly_recap,
                copy_shelf_seconds=c.run_with_you_copy_shelf_seconds)


def window(words, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        for w in Desktop(backend='uia').windows():
            try:
                if any(x in w.window_text() for x in words): return w
            except Exception: pass
        time.sleep(0.5)


def find_control(w, name, kind=None):
    for c in w.descendants():
        try:
            if c.window_text() == name and (kind is None or c.element_info.control_type == kind): return c
        except Exception: pass


def press_c(c, wait=1.5):
    r = c.rectangle(); click((r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(wait)


def settings(page):
    set_scale(150); time.sleep(4)
    subprocess.Popen([str(lib.DIR / 'mozc_tool.exe'), '--mode=config_dialog']); time.sleep(7)
    w = window(['mio の設定']); time.sleep(1)
    place(w.handle, 40, 0, 1100, 1030); time.sleep(2)
    press_c(find_control(w, page, 'CheckBox'))
    return w


def close(w, button='キャンセル'):
    c = find_control(w, button, 'Button')
    if c is not None: press_c(c, 3)
    else: say('NO BUTTON', button)
    if window(['mio の設定'], 2):
        say('still open after', button); w.close(); time.sleep(2)
    set_scale(100); time.sleep(3)


def answer(name):
    for x in Desktop(backend='uia').windows():
        c = find_control(x, name, 'Button')
        if c is not None: press_c(c, 2.5); return True
    say('CONFIRM NOT FOUND', name); shot(f'missing-{VER}', full=True); return False


def scroll_down(w, n=40):
    r = w.rectangle(); mouse_move((r.left + r.right) // 2 + 100, (r.top + r.bottom) // 2); time.sleep(0.3)
    for _ in range(n): wheel(1); time.sleep(0.05)
    time.sleep(1.5)


def enabled_items(w):
    out = []
    for c in w.descendants():
        try:
            t = c.window_text(); k = c.element_info.control_type
            if k in ('CheckBox', 'Spinner', 'Button', 'ComboBox', 'Edit', 'Slider'): out.append((k, t, c.is_enabled()))
        except Exception: pass
    return out


# ---- pictures, and the correction items with live conversion off
for live in (False, True):
    put(use_live_conversion=live)
    w = settings('変換'); say('CONVERSION live', live, J(enabled_items(w))); shot(f'conversion-{VER}-live{int(live)}', full=True)
    if not live:
        more = find_control(w, '補正の細かい設定')
        if more is not None:
            press_c(more); say('MORE live', live, J(enabled_items(w))); scroll_down(w); shot(f'conversion-more-{VER}', full=True)
        else: say('MORE not found')
    close(w)
w = settings('月末まとめ'); shot(f'recap-{VER}', full=True); close(w)

# ---- initial values
EXCLUDE = 'keepass.exe calc.exe'
for n in (1, 2):
    put(run_with_you_typing_history=True, run_with_you_typing_history_minutes=4320, run_with_you_typing_history_exclude_apps=EXCLUDE,
        run_with_you_copy_shelf_seconds=0, use_live_conversion=False)
    commit('rirekinokakunin'); commit('nokorukiroku'); time.sleep(3)
    say('RESET', n, 'before', J(conf()), 'history', J(unseal(PROFILE / 'typing_history.dat')))
    w = settings('学習と履歴')
    b = find_control(w, 'すべて初期値に戻す…', 'Button')
    press_c(b, 2); answer('初期値に戻す')
    if n == 1: shot(f'reset-{VER}', full=True)
    close(w, '保存して閉じる'); time.sleep(5)
    say('RESET', n, 'saved', 'history file', (PROFILE / 'typing_history.dat').exists())
    commit('a'); time.sleep(8)
    say('RESET', n, 'after', J(conf()), 'history file', (PROFILE / 'typing_history.dat').exists(), 'history', J(unseal(PROFILE / 'typing_history.dat')))


# ---- learned next words deleted
def rows():
    f = PROFILE / 'continuation_learned.tsv'
    if not f.exists(): return None
    return [l for l in f.read_text('utf-8', 'replace').splitlines() if l and not l.startswith('#')]


put(run_with_you_typing_history=False, use_live_conversion=False)
# A learned row is put in the file; the server writes it again every 25th
# commit (the count is kept in the file), at most once in 30 seconds.
SEED = 'meta\tcommits\t24\nlearn\tかいぎ\t資料テスト\t3\t0\t2\n'


def one():
    typ('a', 0.02); time.sleep(0.15); key(0x0D, 0.2)


for n in (1, 2, 3):
    lib.ipc(cp.Input(type=cp.Input.SHUTDOWN)); time.sleep(3)
    (PROFILE / 'continuation_learned.tsv').write_text(SEED, 'utf-8', newline='\n')
    subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(10)
    a.front(); esc(); a.set(); one(); t0 = time.time(); time.sleep(1)
    for _ in range(24): one()
    say('NEXT', n, 'written', J(rows()), 'after', int(time.time() - t0))
    w = settings('学習と履歴'); scroll_down(w, 25)
    b = find_control(w, '続きの言葉の学習を消す', 'Button')
    if b is None: say('NEXT button not found')
    else:
        press_c(b, 1.5); answer('消す')
    say('NEXT', n, 'deleted', rows() is None, 'after', int(time.time() - t0))
    a.front(); a.set()
    while time.time() - t0 < 33: time.sleep(0.5)
    one(); time.sleep(2)
    say('NEXT', n, 'one commit later', J(rows()), 'after', int(time.time() - t0))
    close(w)
    time.sleep(62); a.front(); a.set(); one(); time.sleep(2)
    say('NEXT', n, 'after 60s more', J(rows()))
say('DONE settings')
