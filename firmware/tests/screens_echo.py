# Renders the Echo screens into /shots/*.bin (no game played).
import os, framebuf, json
from ui import W, H
buf = bytearray(W * H // 8)
fb = framebuf.FrameBuffer(buf, W, H, framebuf.MONO_VLSB)
try:
    os.mkdir("/shots")
except OSError:
    pass


class Ctx:
    cfg = json.load(open("/config.json"))
    state = {"echo_best": 9}
    def save(self, delay=False): pass


def shot(n):
    open("/shots/%s.bin" % n, "wb").write(buf); print("shot", n)


from apps.echo import Echo
e = Echo(Ctx())
e.draw(fb); shot("echo_intro")
e.seq = [0, 1, 1, 0, 1]; e.state = "watch"; e.draw(fb); shot("echo_watch")
e.state = "input"; e.draw(fb); shot("echo_input")
e.state = "over"; e.score = 11; e.record = True; e.draw(fb); shot("echo_over")
