# Stopwatch with laps. Keeps running in the background.
#   running: L lap, R stop      stopped: L reset, R start
import time
import ui
from ui import W, H, BLACK, WHITE
from app import App


class Stopwatch(App):
    name = "Stopwatch"
    desc = "Count up, with laps"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.running = False
        self.start = 0
        self.acc = 0
        self.laps = []
        self.shown = None

    @property
    def busy(self):
        return self.running

    def elapsed(self, now=None):
        if self.running:
            return self.acc + time.ticks_diff(now or time.ticks_ms(), self.start)
        return self.acc

    def summary(self):
        if self.running:
            return "running: " + ui.fmt_time(self.elapsed())
        if self.acc:
            return "stopped at " + ui.fmt_time(self.acc)
        return ""

    def event(self, ev):
        now = time.ticks_ms()
        if ev == "R":
            if self.running:
                self.acc = self.elapsed(now); self.running = False
            else:
                self.start = now; self.running = True
        elif ev == "L":
            if self.running:
                self.laps.insert(0, self.elapsed(now))
                del self.laps[9:]
            else:
                self.acc = 0; self.laps = []
        self.dirty = True

    def tick(self, now):
        key = self.elapsed(now) // 1000 if self.running else -1
        if key != self.shown:
            self.shown = key; self.dirty = True

    def leds(self, now):
        if self.running:
            return (time.ticks_diff(now, self.start) % 2000 < 40, False)
        return None

    def draw(self, fb):
        fb.fill(WHITE)
        e = self.elapsed()
        ui.header(fb, "Stopwatch", "running" if self.running else ("stopped" if e else ""))
        big = ui.fmt_time(e)
        lap_w = 74 if self.laps else 0
        cx = (W - lap_w) // 2
        if len(big) <= 5 and not self.laps:
            ui.text_center(fb, big, cx, 28, "d84")
            y2 = 92
        else:
            ui.text_center(fb, big, cx, 34, "d56")
            y2 = 80
        if not self.running and e:
            ui.text_center(fb, ".%02d s" % ((e % 1000) // 10), cx, y2, "b16")
        if self.laps:
            x = W - lap_w
            fb.vline(x, 24, ui.FOOT - 24, BLACK)
            n = len(self.laps)
            for i, t in enumerate(self.laps[:4]):
                y = 28 + i * 20
                ui.text(fb, "%d" % (n - i), x + 4, y, "b16")
                ui.text_right(fb, ui.fmt_time(t), W - 4, y, "s14")
        if self.running:
            ui.hints(fb, "lap", "stop")
        else:
            ui.hints(fb, "reset" if e else "", "start")
