# Renders the app menu (one screen per app) into /shots/menu_*.bin, drawn like Manager.draw_menu in main.py.
import os, framebuf, json
import ui
from ui import W, H, WHITE
buf = bytearray(W * H // 8)
fb = framebuf.FrameBuffer(buf, W, H, framebuf.MONO_VLSB)
try:
    os.mkdir("/shots")
except OSError:
    pass


class Ctx:
    cfg = json.load(open("/config.json"))
    state = {}
    def save(self, delay=False): pass
    def status_text(self): return ""


from apps.timer import Timer
from apps.stopwatch import Stopwatch
from apps.counter import Counter
from apps.status import Status
from apps.nametag import Nametag
from apps.reflex import Reflex
from apps.echo import Echo
from apps.drift import Drift
ctx = Ctx()
apps = [Timer(ctx), Stopwatch(ctx), Counter(ctx), Status(ctx), Nametag(ctx), Reflex(ctx), Echo(ctx), Drift(ctx)]
for i, a in enumerate(apps):
    fb.fill(WHITE)
    ui.header(fb, "Trellis Badge", "%d/%d" % (i + 1, len(apps)))
    ui.text_center(fb, a.name, W // 2, 34, "c40")
    s = a.summary()
    if s:
        ui.text_center(fb, s, W // 2, 84, "b16")
    else:
        ui.text_center(fb, a.desc, W // 2, 85, "s14")
    ui.hints(fb, "next", "open", "both: nametag")
    open("/shots/menu_%d_%s.bin" % (i + 1, a.name.lower()), "wb").write(buf)
    print("shot menu", a.name)
