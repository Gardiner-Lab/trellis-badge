# Renders the Reflex screens into /shots/*.bin (no refresh, no round played).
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
    state = {"reflex_best": 231}
    def save(self, delay=False): pass


def shot(n):
    open("/shots/%s.bin" % n, "wb").write(buf); print("shot", n)


from apps.reflex import Reflex
r = Reflex(Ctx())
r.draw(fb); shot("rx_intro_solo")
r.state = "wait"; r.draw(fb); shot("rx_wait")
r.state = "result"; r.result = {"early": None, "who": 1, "ms": 214, "record": True}; r.times = [260, 214]
r.draw(fb); shot("rx_result")
r.result = {"early": 0}; r.draw(fb); shot("rx_falsestart_solo")
r.duel = True; r.state = "intro"; r.draw(fb); shot("rx_intro_duel")
r.state = "result"; r.score = [2, 3]; r.result = {"early": None, "who": 1, "ms": 245}; r.draw(fb); shot("rx_duel_win")
r.score = [5, 3]; r.result = {"early": 1}; r.draw(fb); shot("rx_duel_match")
