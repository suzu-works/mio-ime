"""1.2.58, used (settings changed, things learned, cards kept), then the next
installer over it: the files and settings before and after."""
from r7 import *  # noqa
import hashlib
from protocol import config_pb2
import shelflib as S
lib.start()
c = config()
c.use_live_conversion = False; c.run_with_you_typing_history = True; c.run_with_you_typing_history_minutes = 4320
c.run_with_you_typing_history_exclude_apps = 'keepass.exe'; c.run_with_you_copy_shelf_seconds = 0
i = cp.Input(type=cp.Input.SET_CONFIG); i.config.CopyFrom(c); lib.ipc(i); time.sleep(1)
a = lib.notepad(); lib.hook(a.pid)


def fresh(): a.front(); esc(); a.set(); CALLS.clear()


def pick(keys, word, force=False):
    fresh(); typ(keys); time.sleep(1.0)
    for n in range(14):
        if shown() == word and (n or not force): break
        key(0x20, 0.6)
    ok = shown() == word; key(0x0D, 0.6); say('PICK', keys, word, ok)


def look(tag):
    out = {}
    for keys in ('kouenn', '3', 'kousrei', 'arigatougosaimasu'):
        fresh(); typ(keys); time.sleep(1.4); seen = [shown()]
        key(0x20, 0.9); seen.append(shown()); esc(); a.set(); out[keys] = seen
    say('LOOK', tag, J(out))


for _ in range(3): pick('kouenn', '公演')
for _ in range(2): pick('3', '３', True)
fresh(); typ('arigatougosaimasu'); time.sleep(1.4); key(0x08, 0.9)
for _ in range(2):
    fresh(); typ('kousrei'); time.sleep(0.9); esc(); a.set(); pick('kousei', '更生')
S.open_shelf(); S.copy('pinned-before-update'); S.open_shelf(); S.pin(0); say('PINNED', J(S.pins_file())); S.away()
time.sleep(35); pick('kisha', '記者')
look('before')


def files():
    return {str(f.relative_to(PROFILE)): hashlib.sha256(f.read_bytes()).hexdigest()[:12] for f in sorted(PROFILE.rglob('*'))
            if f.is_file() and f.suffix not in ('.lock', '.ipc', '.log')}


def ver():
    return ps(f"(Get-Item '{lib.DIR}\\mozc_server.exe').VersionInfo.FileVersion")


lib.ipc(cp.Input(type=cp.Input.SYNC_DATA)); time.sleep(3)
conf = config().SerializeToString()
lib.ipc(cp.Input(type=cp.Input.SHUTDOWN)); time.sleep(4)
S.stop(); before = files(); say('VERSION before', ver()); say('FILES before', J(before)); say('PINS before', J(S.pins_file()))
r = run('msiexec', '/i', str(W / 'new.msi'), '/qn', '/norestart', '/l*v', str(W / 'up.log')); time.sleep(20)
after = files(); say('msiexec', r.returncode, 'VERSION after', ver()); say('FILES after install', J(after)); say('PINS after', J(S.pins_file()))
say('CHANGED', J({k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}))
say('VERSION file', hashlib.sha256((lib.DIR / 'mozc_server.exe').read_bytes()).hexdigest()[:16])
subprocess.Popen([lib.BROKER, '--mode=prelaunch_processes']); time.sleep(12)
a.close(); a = lib.notepad(); lib.hook(a.pid)
now = config()
say('CONFIG same', now.SerializeToString() == conf, 'history', now.run_with_you_typing_history, now.run_with_you_typing_history_minutes,
    J(now.run_with_you_typing_history_exclude_apps), 'shelf seconds', now.run_with_you_copy_shelf_seconds, 'live', now.use_live_conversion)
o = config_pb2.Config(); o.ParseFromString(conf)
before_fields = {f.name: str(v) for f, v in o.ListFields()}; now_fields = {f.name: str(v) for f, v in now.ListFields()}
say('CONFIG differs', J({k: (before_fields.get(k, ''), now_fields.get(k, '')) for k in set(before_fields) | set(now_fields) if before_fields.get(k) != now_fields.get(k)}))
S.ensure(); S.open_shelf(); say('SHELF after', J(S.cards(1))); S.shot_shelf('upgrade-shelf'); S.away()
look('after')
final = files()
say('CHANGED after use', J(sorted(k for k in set(before) | set(final) if before.get(k) != final.get(k))))
for n in ('app_conversion_memory.tsv', 'typo_learned.tsv', 'typo_fix_rejected.tsv', 'number_style_learned.tsv'):
    say('FILE after', n, J((PROFILE / n).read_text('utf-8', 'replace').splitlines() if (PROFILE / n).exists() else None))
say('DONE upgrade')
