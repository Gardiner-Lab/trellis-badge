# Trellis Badge firmware - app manager.
#
# Nametag is home: it's what the e-ink keeps showing when the badge is unplugged.
# Buttons:  L (left, GP26) = next / cycle    R (right, GP29) = select / open
#           both together = back (app -> menu -> nametag)
# Any button on the nametag opens the app menu. After `idle_home_s` without a press
# the badge goes back to the nametag (unless a timer/stopwatch app is on screen and running).
# Hold both buttons while plugging in to skip the firmware (safe mode, REPL only).
import time, json, sys, gc
from machine import Pin

VERSION = "0.1.0"

led1 = Pin(28, Pin.OUT, value=0)
led2 = Pin(27, Pin.OUT, value=0)

if Pin(26, Pin.IN, Pin.PULL_DOWN).value() and Pin(29, Pin.IN, Pin.PULL_DOWN).value():
    led1.on(); led2.on(); time.sleep_ms(300); led1.off(); led2.off()
    print("Trellis Badge: safe mode (both buttons held), firmware not started")
    sys.exit()

try:                                   # clock handed over by the setup app's "Send to badge"
    import os, machine
    c = json.load(open("/clock.json"))
    os.remove("/clock.json")
    machine.RTC().datetime(tuple(c) + (0,))
except Exception:
    pass

import ui
from ui import W, H, BLACK, WHITE
from epd import EPD
from buttons import Buttons
from apps.nametag import draw_badge, Nametag
from apps.timer import Timer
from apps.stopwatch import Stopwatch
from apps.counter import Counter
from apps.status import Status
from apps.reflex import Reflex
from apps.echo import Echo
from apps.drift import Drift

DEFAULT_CFG = {
    "badges": [{"company": "Trellis Badge", "name": "Your Name",
                "details": ["Edit /config.json", "to set up this badge"]}],
    "statuses": [], "idle_home_s": 90, "max_partials": 150,
}


class Ctx:
    def __init__(self):
        try:
            self.cfg = json.load(open("/config.json"))
        except Exception as e:
            print("config.json:", e)
            self.cfg = DEFAULT_CFG
        for k, v in DEFAULT_CFG.items():
            self.cfg.setdefault(k, v)
        try:
            self.state = json.load(open("/state.json"))
        except Exception:
            self.state = {}
        self._save_at = None

    def save(self, delay=False):
        """Persist state.json now, or ~3 s after the last change (delay=True, saves flash wear)."""
        self._save_at = time.ticks_add(time.ticks_ms(), 3000 if delay else 0)

    def flush(self, now):
        if self._save_at is not None and time.ticks_diff(now, self._save_at) >= 0:
            self._save_at = None
            with open("/state.json", "w") as f:
                json.dump(self.state, f)

    def badge(self):
        b = self.cfg["badges"]
        return b[self.state.get("badge", 0) % len(b)]

    def status_text(self):
        i = self.state.get("status", 0)
        if i == -1:                      # filled-in template from the Status app
            return self.state.get("status_custom", "")
        s = self.cfg.get("statuses") or []
        return s[i - 1] if 0 < i <= len(s) else ""


class Manager:
    def __init__(self):
        self.ctx = ctx = Ctx()
        self.epd = EPD()
        self.btn = ctx.btn = Buttons()
        self.apps = [Timer(ctx), Stopwatch(ctx), Counter(ctx), Status(ctx), Nametag(ctx),
                     Reflex(ctx), Echo(ctx), Drift(ctx)]          # games last
        self.mi = 0
        self.mode = "home"
        self.cur = None
        self.dirty = True
        self.full = True
        self.last_draw = time.ticks_ms()
        self.blink_until = 0
        self.idle_ms = ctx.cfg["idle_home_s"] * 1000
        self.max_partials = ctx.cfg["max_partials"]

    # -- navigation ----------------------------------------------------------
    def go(self, mode, app=None):
        self.mode = mode
        self.cur = app
        if app:
            app.enter()
        self.dirty = True
        self.full = True      # new screen: clean full refresh

    def handle(self, ev):
        m = self.mode
        if m == "home":
            if ev != "BOTH":
                self.go("menu")
        elif m == "menu":
            if ev == "BOTH":
                self.go("home")
            elif ev == "L":
                self.mi = (self.mi + 1) % len(self.apps); self.dirty = True
            elif ev == "LH":
                self.mi = (self.mi - 1) % len(self.apps); self.dirty = True
            elif ev in ("R", "RH"):
                self.go("app", self.apps[self.mi])
        else:
            if ev == "BOTH":
                self.go("menu")
            else:
                r = self.cur.event(ev)
                if r in ("home", "menu"):
                    self.go(r)

    # -- drawing ---------------------------------------------------------------
    def draw_menu(self, fb):
        fb.fill(WHITE)
        a = self.apps[self.mi]
        ui.header(fb, "Trellis Badge", "%d/%d" % (self.mi + 1, len(self.apps)))
        ui.text_center(fb, a.name, W // 2, 34, "c40")
        s = a.summary()
        if s:
            ui.text_center(fb, s, W // 2, 84, "b16")
        else:
            ui.text_center(fb, a.desc, W // 2, 85, "s14")
        ui.hints(fb, "next", "open", "both: nametag")

    def render(self):
        fb = self.epd.fb
        if self.mode == "home":
            draw_badge(fb, self.ctx.badge(), self.ctx.status_text())
        elif self.mode == "menu":
            self.draw_menu(fb)
        else:
            self.cur.draw(fb)
            self.cur.dirty = False
        auto = self.epd.partials >= self.max_partials
        if self.mode == "app":
            auto = (auto and not self.cur.no_auto_full) or self.cur.want_full
            self.cur.want_full = False
        full = self.full or self.mode == "home" or auto
        self.epd.update(full=full)
        self.dirty = self.full = False
        self.last_draw = time.ticks_ms()

    # -- LEDs ------------------------------------------------------------------
    def leds(self, now):
        want = None
        for a in self.apps:            # alarms win wherever you are
            v = a.leds(now)
            if v and (want is None or a is self.cur or (v[0] and v[1])):
                want = v
        l1, l2 = want or (False, False)
        if time.ticks_diff(self.blink_until, now) > 0 and not (self.mode == "app" and not self.cur.ack_blink):
            l1 = True                  # short blink = button press acknowledged
        led1.value(l1); led2.value(l2)

    # -- main loop -------------------------------------------------------------
    def run(self):
        while True:
            now = time.ticks_ms()
            for a in self.apps:
                if a.background(now) and a is not self.cur:
                    self.go("app", a)  # e.g. timer finished: show the alarm
            ev = self.btn.get()
            if ev:
                self.blink_until = time.ticks_add(now, 40)
                self.handle(ev)
            if self.mode == "app":
                self.cur.tick(now)
                if self.cur.dirty:
                    self.dirty = True
            if (self.mode != "home" and self.btn.idle_ms() > self.idle_ms
                    and not (self.mode == "app" and self.cur.busy)):
                self.go("home")
            self.leds(now)
            if self.dirty:
                self.render()
                gc.collect()
            elif self.epd.powered and time.ticks_diff(now, self.last_draw) > 5000:
                self.epd.power_off()
            self.ctx.flush(now)
            time.sleep_ms(20)


def crash_screen(e):
    import io
    buf = io.StringIO()
    sys.print_exception(e, buf)
    msg = buf.getvalue()
    print(msg)
    try:
        with open("/error.log", "w") as f:
            f.write(msg)
    except Exception:
        pass
    try:
        epd = EPD()
        fb = epd.fb
        fb.fill(WHITE)
        ui.header(fb, "Trellis Badge error", VERSION)
        y = 28
        for ln in msg.split("\n")[-6:]:
            fb.text(ln.strip()[:36], 4, y, BLACK); y += 12
        ui.hints(fb, "", "", "details in /error.log - press a button to restart")
        epd.update(full=True)
    except Exception as e2:
        print("crash screen failed:", e2)
    b1, b2 = Pin(26, Pin.IN, Pin.PULL_DOWN), Pin(29, Pin.IN, Pin.PULL_DOWN)
    while not (b1.value() or b2.value()):
        led1.toggle(); time.sleep_ms(500)
    import machine
    machine.reset()


try:
    Manager().run()
except KeyboardInterrupt:
    led1.off(); led2.off()
    raise
except Exception as e:
    crash_screen(e)
