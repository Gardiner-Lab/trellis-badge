# Renders every screen into the framebuffer on the badge and saves it to /shots/*.bin
# (no display refresh). Pull with mpremote and convert with tests/shots_to_png.py.
import os, time, framebuf, sys
sys.modules.pop("main", None)
import ui
from ui import W, H
buf = bytearray(W * H // 8)
fb = framebuf.FrameBuffer(buf, W, H, framebuf.MONO_VLSB)
try:
    os.mkdir("/shots")
except OSError:
    pass


class FakeCtx:
    def __init__(self):
        import json
        self.cfg = json.load(open("/config.json"))
        self.state = {}
    def save(self, delay=False): pass
    def status_text(self):
        i = self.state.get("status", 0); s = self.cfg["statuses"]
        return s[i - 1] if 0 < i <= len(s) else ""


def shot(name):
    with open("/shots/%s.bin" % name, "wb") as f:
        f.write(buf)
    print("shot", name)


ctx = FakeCtx()
from apps.nametag import draw_badge, Nametag
from apps.timer import Timer
from apps.stopwatch import Stopwatch
from apps.counter import Counter
from apps.status import Status

for i in range(len(ctx.cfg["badges"])):
    draw_badge(fb, ctx.cfg["badges"][i]); shot("home%d" % i)
ctx.state["status"] = 1
draw_badge(fb, ctx.cfg["badges"][0], ctx.status_text()); shot("home_status_long")
ctx.state["status"] = 3
draw_badge(fb, ctx.cfg["badges"][0], ctx.status_text()); shot("home_status_short")
ctx.state["status"] = 0

t = Timer(ctx); t.draw(fb); shot("timer_pick")
t.event("R"); time.sleep_ms(1200); t.event("L"); t.draw(fb); shot("timer_run")
t.event("R"); t.draw(fb); shot("timer_pause")
t.mode = "done"; t.done_at = time.ticks_add(time.ticks_ms(), -12000); t.draw(fb); shot("timer_done")

s = Stopwatch(ctx); s.event("R"); time.sleep_ms(1100); s.event("L"); time.sleep_ms(300); s.event("L")
s.draw(fb); shot("stopwatch_run"); s.event("R"); s.draw(fb); shot("stopwatch_stop")

c = Counter(ctx)
for e in "LLLRLRRL":
    c.event(e)
c.draw(fb); shot("counter"); c.event("RH"); c.draw(fb); shot("counter_reset_armed")

st = Status(ctx); st.enter(); st.event("L"); st.draw(fb); shot("status")
n = Nametag(ctx); n.enter(); n.event("L"); n.draw(fb); shot("nametag_pick")
print("done")
