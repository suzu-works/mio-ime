"""Items 1 and 2: the CapsLock (英数) key and the 変換 key, and the gray word
taken with Tab / Enter. Prints what the window holds and what the server says."""
from lib import *  # noqa
import lib

start()
a = lib.notepad()
lib.hook(a.pid)


def state():
    return f"mode={NOW['mode']} 標準変換={plain()}"


def probe():
    """What a letter typed now becomes."""
    a.set(); tap('a'); time.sleep(0.7); tap('enter'); time.sleep(0.5); t = a.text(); esc(); a.set(); time.sleep(0.2)
    return t


def to_kana():
    esc(); a.set()
    probe()
    if NOW['mode'] == 'HALF_ASCII': key(EISU, 0.5)
    set_plain(False); probe()
    assert NOW['mode'] == 'HIRAGANA' and not plain(), state()


def to_a():
    to_kana(); key(EISU, 0.5); t = probe()
    assert NOW['mode'] == 'HALF_ASCII' and t == 'a', (state(), t)


# ---- 1. CapsLock with nothing typed ----
for rnd in (1, 2, 3):
    to_kana()
    seq = []
    for i in range(1, 7):
        key(EISU, 0.6); t = probe(); seq.append(f"{t}({'標準' if plain() else 'mio'})")
    say('M1 eisu-6', rnd, ' '.join(seq))
# from 標準変換 (set in the settings file)
for rnd in (1, 2, 3):
    to_kana(); set_plain(True)
    seq = [f"start:{probe()}(標準={plain()})"]
    for i in range(4):
        key(EISU, 0.6); t = probe(); seq.append(f"{t}({'標準' if plain() else 'mio'})")
    say('M1 eisu-from-plain', rnd, ' '.join(seq))
set_plain(False)

# ---- 1. CapsLock while typing ----
SEQS = {
    'typing': [('t', 'kyouha'), ('k', EISU), ('t', 'abc')],
    'typing-twice': [('t', 'nihongo'), ('k', EISU), ('k', EISU), ('t', 'desu')],
    'converting': [('t', 'kyouha'), ('k', 0x20), ('k', 0x20), ('k', EISU), ('t', 'abc')],
    'typing-shift-eisu': [('t', 'kyouha'), ('k', EISU), ('t', 'mio'), ('k', EISU), ('t', 'desu')],
}
for rnd in (1, 2, 3):
    for name, steps in SEQS.items():
        to_kana(); seen = []
        for what, v in steps:
            if what == 't': letters(v)
            else: key(v)
            time.sleep(0.9); seen.append(a.text())
        tap('enter'); time.sleep(0.6); done = a.text()
        a.set(); nxt = probe()
        say('M1 composing', name, rnd, J(seen), 'enter->', J(done), 'next letter', J(nxt), state())

# ---- 2. 変換 with nothing selected ----
for rnd in (1, 2, 3):
    for start_name, go in (('あ', to_kana), ('A', to_a)):
        go(); seq = []
        for i in range(3):
            key(HENKAN, 0.7); t = probe(); seq.append(f"{t}({'標準' if plain() else 'mio'})")
        say('M2 henkan from', start_name, rnd, ' '.join(seq), state())
    to_kana(); set_plain(True); seq = []
    for i in range(2):
        key(HENKAN, 0.7); t = probe(); seq.append(f"{t}({'標準' if plain() else 'mio'})")
    say('M2 henkan from 標準', rnd, ' '.join(seq))
    set_plain(False)

# ---- 2. 変換 with a selection ----
for rnd in (1, 2, 3):
    for start_name, go in (('あ', to_kana), ('A', to_a)):
        go(); a.set('これは万華鏡です'); user32.SendMessageW(a.edit, 0x00B1, 3, 6); time.sleep(0.5)
        m = len(CALLS); key(HENKAN, 1.2)
        rev = any('CONVERT_REVERSE' in c[1] for c in CALLS[m:])
        shown, win = a.text(), len(cand_windows())
        key(HENKAN, 0.8); win2 = len(cand_windows())
        if rnd == 1: shot(f'henkan-sel-{VER}-{"a" if start_name == "A" else "hira"}', (100, 80, 900, 560))
        tap('enter'); time.sleep(0.6)
        say('M2 selected from', start_name, rnd, 'reconvert', rev, 'text', J(shown), 'cand windows', win, win2, 'after enter', J(a.text()), state())
        esc()

# ---- 2. 変換 while typing ----
for rnd in (1, 2, 3):
    for name, keys, n in (('one', 'kouenn', 1), ('two', 'kouenn', 2), ('sentence', 'kyouhaiitennkidesu', 1)):
        to_kana(); letters(keys); time.sleep(1.2); seen = [a.text()]
        for i in range(n): key(HENKAN, 0.8); seen.append(a.text())
        win = len(cand_windows()); tap('enter'); time.sleep(0.6)
        say('M2 composing', name, rnd, J(seen), 'cand windows', win, 'enter->', J(a.text()), state())

# ---- 6. the gray word with Tab / Enter ----
to_kana()
say('GRAY config key', type(config()).InlineCompletionAcceptKey.Name(config().run_with_you_inline_accept_key))
for rnd in (1, 2, 3):
    for k in ('tab', 'enter'):
        a.set(); letters('siryouwookuttekudasai'); time.sleep(1.5); tap('enter'); time.sleep(1.2); taught = a.text(); esc(); a.set()
        letters('siryou'); time.sleep(1.2); tap('space'); time.sleep(1.5)
        if rnd == 1: shot(f'gray-{VER}-{k}-a', (100, 80, 900, 380))
        tap(k); time.sleep(1.2); first = a.text()
        if rnd == 1: shot(f'gray-{VER}-{k}-b', (100, 80, 900, 380))
        tap('enter'); time.sleep(0.8)
        say('GRAY', k, rnd, 'taught', J(taught), 'after key', J(first), 'then enter', J(a.text()))
        esc()
say('DONE modes')
