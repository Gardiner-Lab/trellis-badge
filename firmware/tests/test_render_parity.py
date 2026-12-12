"""Checks the PC preview renderer against framebuffers dumped from the real badge.
    python tests/test_render_parity.py <dir with home*.bin from tests/screens.py>"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import badge_render as br
from PIL import ImageChops

DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "device")
cfg = json.load(open(os.path.join(DEV, "config.json")))
shots = sys.argv[1]
cases = [("home%d" % i, b, "") for i, b in enumerate(cfg["badges"])]
cases += [("home_status_long", cfg["badges"][0], cfg["statuses"][0]),
          ("home_status_short", cfg["badges"][0], cfg["statuses"][2])]
bad = 0
for name, b, st in cases:
    pc, _ = br.draw_badge(b, st, DEV)
    dev = br.screen_from_bin(os.path.join(shots, name + ".bin"))
    diff = ImageChops.difference(pc, dev).getbbox()
    print("%-20s %s" % (name, "identical" if diff is None else "DIFFERS in %s" % (diff,)))
    bad += diff is not None
sys.exit(1 if bad else 0)
