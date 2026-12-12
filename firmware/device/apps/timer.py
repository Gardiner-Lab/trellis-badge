# Countdown timer. Keeps running when you leave it; the alarm screen jumps to the front.
#   pick:  L next preset, hold L previous, R start
#   run:   L +1 min, R pause, hold R stop
#   pause: L +1 min, R resume, hold R stop
#   done:  any button dismisses (LEDs flash, overtime counts up)
import time
import ui
from ui import W, H, BLACK, WHITE
from app import App

DEFAULT_PRESETS = [30, 60, 120, 180, 300, 600, 900, 1200, 1800, 2700, 3600, 5400, 7200]


def label(sec):
    if sec < 60:
        return "%d s" % sec
    if sec < 3600 or sec % 3600:
        return "%d min" % (sec // 60)
    return "%d h" % (sec // 3600)


class Timer(App):
    name = "Timer"
    desc = "Countdown with alarm"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.presets = ctx.cfg.get("timer_presets") or DEFAULT_PRESETS
        self.pi = ctx.state.get("timer_preset", 4) % len(self.presets)
        self.mode = "pick"
        self.total = 0          # ms
        self.deadline = 0       # ticks_ms when it hits zero (run)
        self.left = 0           # ms left (pause)
        self.done_at = 0
        self.shown = None
        self.alarm_quiet_after = ctx.cfg.get("alarm_flash_s", 60) * 1000

    @property
    def busy(self):
        return self.mode != "pick"

    def remaining(self, now):
        if self.mode == "run":
            return time.ticks_diff(self.deadline, now)
        if self.mode == "pause":
            return self.left
        return 0

    def summary(self):
        now = time.ticks_ms()
        if self.mode == "run":
            return "running: %s left" % ui.fmt_time(self.remaining(now) + 999)
        if self.mode == "pause":
            return "paused: %s left" % ui.fmt_time(self.left + 999)
        if self.mode == "done":
            return "TIME'S UP"
        return ""

    def start(self):
        self.total = self.presets[self.pi] * 1000
        self.deadline = time.ticks_add(time.ticks_ms(), self.total)
        self.mode = "run"
        self.ctx.state["timer_preset"] = self.pi
        self.ctx.save()

    def event(self, ev):
        now = time.ticks_ms()
        m = self.mode
        if m == "pick":
            if ev == "L":
                self.pi = (self.pi + 1) % len(self.presets)
            elif ev == "LH":
                self.pi = (self.pi - 1) % len(self.presets)
            elif ev in ("R", "RH"):
                self.start()
        elif m in ("run", "pause"):
            if ev == "L":
                self.total += 60000
                if m == "run":
                    self.deadline = time.ticks_add(self.deadline, 60000)
                else:
                    self.left += 60000
            elif ev == "R":
                if m == "run":
                    self.left = self.remaining(now); self.mode = "pause"
                else:
                    self.deadline = time.ticks_add(now, self.left); self.mode = "run"
            elif ev == "RH":
                self.mode = "pick"
        elif m == "done":
            self.mode = "pick"
        self.dirty = True

    def _step(self, now):
        """Advance state; returns True when the alarm just went off."""
        if self.mode == "run" and time.ticks_diff(self.deadline, now) <= 0:
            self.mode = "done"; self.done_at = self.deadline; self.dirty = True
            return True
        return False

    def tick(self, now):
        self._step(now)
        if self.mode == "run":
            key = (self.remaining(now) + 999) // 1000
        elif self.mode == "done":
            key = time.ticks_diff(now, self.done_at) // 1000
        else:
            key = None
        if key != self.shown:
            self.shown = key; self.dirty = True

    def background(self, now):
        return self._step(now)

    def leds(self, now):
        if self.mode == "done":
            t = time.ticks_diff(now, self.done_at)
            if t < self.alarm_quiet_after:          # fast alternate flash
                ph = (t // 125) % 2
                return (ph == 0, ph == 1)
            on = t % 2000 < 80 or 200 < t % 2000 < 280   # then a double blink every 2 s
            return (on, on)
        if self.mode == "run":
            on = time.ticks_diff(self.deadline, now) % 2000 < 40    # heartbeat
            return (False, on)
        return None

    def draw(self, fb):
        now = time.ticks_ms()
        fb.fill(WHITE)
        m = self.mode
        if m == "done":
            fb.fill(BLACK)
            ui.text_center(fb, "TIME'S UP", W // 2, 8, "c40", WHITE)
            over = time.ticks_diff(now, self.done_at)
            ui.text_center(fb, "+" + ui.fmt_time(over), W // 2, 58, "d56", WHITE)
            ui.hints(fb, "", "", "any button: OK", invert=True)
            return
        if m == "pick":
            sec = self.presets[self.pi]
            ui.header(fb, "Timer", "%d/%d" % (self.pi + 1, len(self.presets)))
            big = ui.fmt_time(sec * 1000)
            ui.text_center(fb, big, W // 2, 30, "d84" if len(big) <= 5 else "d56")
            ui.hints(fb, "next", "start", "hold L: back")
            return
        rem = self.remaining(now)
        ui.header(fb, "Timer  " + label(self.total // 1000),
                  "PAUSED" if m == "pause" else "running")
        big = ui.fmt_time(rem + 999)
        f = "d84" if len(big) <= 5 else "d56"
        ui.text_center(fb, big, W // 2, 28 if f == "d84" else 36, f)
        ui.bar(fb, 8, 93, W - 16, 10, 1 - rem / self.total if self.total else 0)
        ui.hints(fb, "+1 min", "resume" if m == "pause" else "pause", "hold R: stop")
