# Two-way tally counter (e.g. blue/white colonies, live/dead cells). Counts are saved.
#   L +1 left, R +1 right, hold L undo last, hold R twice reset
import time
import ui
from ui import W, H, BLACK, WHITE
from app import App


class Counter(App):
    name = "Counter"
    desc = "Two-way tally, saved"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.labels = (ctx.cfg.get("counter_labels") or ["A", "B"])[:2]
        c = ctx.state.get("counts") or [0, 0]
        self.counts = [int(c[0]), int(c[1])]
        self.hist = []
        self.armed_until = None

    def summary(self):
        a, b = self.counts
        return "%s %d  /  %s %d" % (self.labels[0], a, self.labels[1], b) if a or b else ""

    def _changed(self):
        self.ctx.state["counts"] = list(self.counts)
        self.ctx.save(delay=True)
        self.dirty = True

    def event(self, ev):
        if ev in ("L", "R"):
            i = 0 if ev == "L" else 1
            self.counts[i] += 1
            self.hist.append(i); del self.hist[:-200]
            self.armed_until = None
            self._changed()
        elif ev == "LH":
            if self.hist:
                self.counts[self.hist.pop()] -= 1
                self._changed()
        elif ev == "RH":
            if self.armed_until is not None:
                self.counts = [0, 0]; self.hist = []; self.armed_until = None
                self._changed()
            else:
                self.armed_until = time.ticks_add(time.ticks_ms(), 3000)
                self.dirty = True

    def tick(self, now):
        if self.armed_until is not None and time.ticks_diff(now, self.armed_until) > 0:
            self.armed_until = None; self.dirty = True

    def draw(self, fb):
        fb.fill(WHITE)
        a, b = self.counts
        t = a + b
        ui.header(fb, "Counter", "total %d" % t)
        fb.vline(W // 2, 28, 72, BLACK)
        for i, (lbl, v) in enumerate(zip(self.labels, self.counts)):
            cx = W // 4 + i * W // 2
            ui.text_center(fb, lbl, cx, 28, "b16")
            s = str(v)
            ui.text_center(fb, s, cx, 48, "d56" if len(s) <= 4 else "c40")
            if t:
                ui.text_center(fb, "%d%%" % round(100 * v / t), cx, 91, "s14")
        if self.armed_until is not None:
            ui.hints(fb, "", "", "hold R again to RESET both", invert=True)
        else:
            ui.hints(fb, "+1", "+1", "hold L: undo  R: reset")
