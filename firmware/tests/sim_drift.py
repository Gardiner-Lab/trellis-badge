"""Runs device/apps/drift.py's game logic on the PC with stubbed hardware and a simple autopilot
(one decision per frame, like a player at ~2 fps). Checks the game is passable.
    python tests/sim_drift.py"""
import random, sys, time, types
from pathlib import Path
DEV = Path(__file__).resolve().parent.parent / "device"

# --- stubs for MicroPython modules -------------------------------------------------
m = types.ModuleType("machine")
class Pin:
    OUT = IN = PULL_DOWN = 0
    def __init__(self, *a, **k): pass
    def on(self): pass
    def off(self): pass
m.Pin = Pin
sys.modules["machine"] = m
ui = types.ModuleType("ui"); ui.W, ui.H, ui.BLACK, ui.WHITE = 296, 128, 0, 1
sys.modules["ui"] = ui
time.sleep_ms = lambda ms: None
sys.path.insert(0, str(DEV))
sys.path.insert(0, str(DEV / "apps"))
import drift  # noqa: E402


class Ctx:
    def __init__(self): self.state = {}
    def save(self, delay=False): pass
    class btn:
        @staticmethod
        def clear(): pass


def run(seed, skill, trace=False):
    random.seed(seed)
    g = drift.Drift(Ctx())
    g.start()
    frames, hist = 0, []
    while g.state == "play" and frames < 3000:
        # autopilot: aim for the middle of the next gap, using only this frame's position
        nxt = [s for s in g.stems if s[0] + drift.STEM_W >= drift.PX - drift.R]
        target = (nxt[0][1] + nxt[0][2] / 2) if nxt else 60
        predicted = g.y + min(drift.VMAX, g.vy + drift.GRAV)
        p = predicted > target + skill * random.uniform(-6, 6) + 4
        if p:
            g.event("R")
        hist.append("y=%4d vy=%3d puff=%d target=%3d stems=%s" % (
            g.y, g.vy, p, target, [(s[0], s[1], s[1] + s[2]) for s in nxt[:2]]))
        g.tick(0)
        frames += 1
    if trace:
        print("score", g.score, "died at y", g.y)
        for h in hist[-6:]:
            print("   ", h)
    return g.score, frames


def oracle_action(g, depth=10):
    """True if puffing now is part of some sequence that survives the next `depth` frames
    (exhaustive search with memo; uses copies of the real game, random state restored)."""
    import copy
    rs = random.getstate()
    memo = {}

    def alive(game, d):
        if game.state != "play":
            return False
        if d == 0:
            return True
        key = (d, game.y, game.vy)
        if key in memo:
            return memo[key]
        ok = False
        for puff in (False, True):
            c = copy.deepcopy(game)
            if puff:
                c.puff = True
            random.setstate(rs)
            c.tick(0)
            if alive(c, d - 1):
                ok = True
                break
        memo[key] = ok
        return ok

    res = None
    for puff in (False, True):
        c = copy.deepcopy(g)
        c.puff = puff
        random.setstate(rs)
        c.tick(0)
        memo.clear()
        if alive(c, depth - 1):
            res = puff
            break
    random.setstate(rs)
    return bool(res)


def run_oracle(seed, s0, limit):
    random.seed(seed)
    g = drift.Drift(Ctx())
    g.start(); g.score = s0
    while g.state == "play" and g.score - s0 < limit:
        if oracle_action(g):
            g.event("R")
        g.tick(0)
    return g.score - s0


if "--oracle" in sys.argv:
    for s0 in (0, 20, 40):
        got = [run_oracle(s, s0, 60) for s in range(12)]
        print("oracle from score %2d: passed %s (limit 60)" % (s0, got))
    sys.exit()

if "--late" in sys.argv:
    # start runs at score 20 / 30 / 40 / 50 to check the late game is hard but still passable
    # (score is set directly, so difficulty starts there; "survived" = gaps passed after that)
    orig = drift.Drift.start
    for s0 in (20, 30, 40, 50):
        def start(self, s0=s0):
            orig(self); self.score = s0
        drift.Drift.start = start
        got = sorted(run(s, 0.0)[0] - s0 for s in range(200))
        print("perfect bot from score %d: median %3d more gaps, 10th pct %3d, best %3d, never passes one: %d%%"
              % (s0, got[100], got[20], got[-1], sum(1 for g in got if g == 0) / 2))
    drift.Drift.start = orig
    sys.exit()

if "--trace" in sys.argv:
    for s in range(3):
        run(s, 0.0, trace=True)
    sys.exit()


for skill, label in ((0.0, "perfect timing"), (1.0, "sloppy timing")):
    scores = [run(s, skill)[0] for s in range(200)]
    scores.sort()
    print("%-15s median %3d stems, 10th pct %3d, best %3d" % (
        label, scores[100], scores[20], scores[-1]))
