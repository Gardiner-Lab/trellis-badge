# Renders Drift screens into /shots/*.bin: intro, mid-run (autopilot), game over.
import os, framebuf, json, random
from ui import W, H
buf = bytearray(W * H // 8)
fb = framebuf.FrameBuffer(buf, W, H, framebuf.MONO_VLSB)
try:
    os.mkdir("/shots")
except OSError:
    pass


class Ctx:
    cfg = json.load(open("/config.json"))
    state = {"drift_best": 12}
    def save(self, delay=False): pass
    class btn:
        @staticmethod
        def clear(): pass


def shot(n):
    open("/shots/%s.bin" % n, "wb").write(buf); print("shot", n)


from apps import drift
g = drift.Drift(Ctx())
g.draw(fb); shot("drift_intro")
random.seed(3)
g.start()
for i in range(60):
    nxt = [s for s in g.stems if s[0] + drift.STEM_W >= drift.PX - drift.R]
    target = (nxt[0][1] + nxt[0][2] // 2) if nxt else 60
    if g.y + min(drift.VMAX, g.vy + drift.GRAV) > target + 4:
        g.event("R")
    g.tick(0)
    if i in (25, 45):
        g.draw(fb); shot("drift_run%d" % i)
g.game_over(); g.draw(fb); shot("drift_over")
