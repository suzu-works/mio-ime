"""msime.py WORKDIR APP: the address bar clicks with the input method that
comes with Windows, if the test machine has one. No mio involved."""
import os
os.environ.setdefault('VER', 'msime')
from r8 import *  # noqa
APP = sys.argv[2]
set_resolution(1920, 1080); time.sleep(2)
for h, title, cls, _ in windows():
    if cls not in ('Shell_TrayWnd', 'Progman', 'WorkerW') and title: user32.ShowWindow(h, 6)


def language():
    ps("$l = New-WinUserLanguageList ja-JP; $l[0].InputMethodTips.Clear(); "
       f"$l[0].InputMethodTips.Add('{lib.MS_TIP}'); $l.Add('en-US'); Set-WinUserLanguageList $l -Force; "
       f"Set-WinDefaultInputMethodOverride -InputTip '{lib.MS_TIP}'")


say('CAPABILITY', ps("Get-WindowsCapability -Online -Name 'Language.Basic~~~ja-JP*' | % { $_.Name + ' ' + $_.State }"))
language(); serve()


class Ms(Page):
    def ime_on(self):
        for n in range(4):
            focus(self.h); press(*self.end_of('i')); time.sleep(0.8)
            tap('a'); time.sleep(1.0); v = val('i')
            say('IME', n, repr(v))
            key(0x1B, 0.1); key(0x1B, 0.1); ask('reset'); time.sleep(0.3)
            if v == 'あ': return
            press(*self.end_of('i')); time.sleep(0.5); key(0x19, 0.8)
        raise RuntimeError('no Japanese input')


try:
    P = Ms(APP)
except RuntimeError:
    say('CAPABILITY add', ps("Add-WindowsCapability -Online -Name 'Language.Basic~~~ja-JP~0.0.1.0' | Out-String")[:300])
    language(); time.sleep(10)
    P = Ms(APP)
PRE = '前から書いた文章です'
for mode in ('typing', 'conv'):
    for n in (1, 2, 3):
        for f in ('i', 't', 'c'):
            for pre in ('', PRE):
                sid = f'{APP}/{f}/{mode}/{"filled" if pre else "empty"}#{n}'
                try:
                    clean(P)
                    if pre: ask('set:' + J({f: pre})); time.sleep(0.2)
                    press(*P.end_of(f)); time.sleep(0.6); typ('asitanoyotei'); time.sleep(1.3)
                    if mode == 'conv': key(0x20, 0.9)
                    was = val(f)[len(pre):]
                    press(*P.address()); time.sleep(1.5); after = val(f)
                    if n == 1 and f == 'i' and not pre: shot(f'address-msime-{APP}-{mode}', (0, 0, 1200, 300))
                    press(*P.margin()); time.sleep(0.6); press(*P.end_of(f)); time.sleep(1.2); back = val(f)
                    typ('inu'); time.sleep(1.0); key(0x0D, 0.9); got = val(f)
                    say('R', sid, J(dict(was=was, after=after, back=back, got=got, lost=was not in got, double=got.count(was) > 1)))
                except Exception as e:
                    say('R', sid, J(dict(error=repr(e)))); time.sleep(1)
say('DONE msime')
