# Reflex: reaction-time game on the LEDs (they switch instantly; the e-ink only shows results).
#   Solo: wait for the lights, press any button. Time in ms, best time saved.
#   Duel: left player vs right player, first press after the lights wins; first to 5.
#   A press before the lights is a false start.
import time, random
from machine import Pin
import ui
from ui import W, H, BLACK, WHITE
from app import App

WIN = 5


def rating(ms):
    for lim, txt in ((180, "Lightning!"), (220, "Excellent"), (260, "Great"), (320, "Good"), (400, "OK")):
        if ms < lim:
            return txt
    return "Sleepy?"


class Reflex(App):
    name = "Reflex"
    desc = "Reaction game: solo or duel"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.b = (Pin(26, Pin.IN, Pin.PULL_DOWN), Pin(29, Pin.IN, Pin.PULL_DOWN))
        self.led_pins = (Pin(28, Pin.OUT), Pin(27, Pin.OUT))
        self.duel = False
        self.reset_session()

    def reset_session(self):
        self.state = "intro"
        self.times = []
        self.score = [0, 0]
        self.result = None
        self.wait_drawn = False

    @property
    def busy(self):
        return self.state == "wait"

    def enter(self):
        self.reset_session()
        self.dirty = True

    def summary(self):
        best = self.ctx.state.get("reflex_best")
        return ("best %d ms" % best) if best else ""

    # -- input ---------------------------------------------------------------------
    def event(self, ev):
        s = self.state
        if s == "intro":
            if ev == "L":
                self.duel = not self.duel
            elif ev == "R":
                self.state = "wait"
        elif s == "result":
            if self.duel and max(self.score) >= WIN:
                self.reset_session()           # match over: back to the start screen
            elif ev == "L" and not self.duel:
                self.reset_session()
            else:
                self.state = "wait"
        self.wait_drawn = False
        self.dirty = True

    def tick(self, now):
        if self.state == "wait" and self.wait_drawn:
            self.play_round()
            self.state = "result"
            self.dirty = True

    # -- the round (blocking for a few seconds, polls the pins directly) -------------
    def pressed(self):
        return self.b[0].value(), self.b[1].value()

    def play_round(self):
        rnd = self.ctx.btn
        # make sure nobody is still holding a button
        t = time.ticks_ms()
        while any(self.pressed()) and time.ticks_diff(time.ticks_ms(), t) < 2000:
            pass
        delay = random.randint(1500, 5000)
        t0 = time.ticks_ms()
        early = None
        while time.ticks_diff(time.ticks_ms(), t0) < delay:
            a, b = self.pressed()
            if a or b:
                early = 0 if a else 1
                break
        res = {"early": early}
        if early is None:
            for led in self.led_pins:
                led.on()
            go = time.ticks_us()
            who, ms = None, None
            while time.ticks_diff(time.ticks_us(), go) < 2_000_000:
                a, b = self.pressed()
                if a or b:
                    ms = time.ticks_diff(time.ticks_us(), go) // 1000
                    who = 0 if a and not b else (1 if b and not a else random.randint(0, 1))
                    break
            for led in self.led_pins:
                led.off()
            res.update(who=who, ms=ms)
        self.result = res
        # score it
        if self.duel:
            if early is not None:
                self.score[1 - early] += 1
            elif res["who"] is not None:
                self.score[res["who"]] += 1
        elif early is None and res["ms"] is not None:
            self.times.append(res["ms"])
            best = self.ctx.state.get("reflex_best")
            if best is None or res["ms"] < best:
                self.ctx.state["reflex_best"] = res["ms"]
                res["record"] = True
                self.ctx.save(delay=True)
        # wait for release so the press doesn't also count as "next", then drop queued events
        t = time.ticks_ms()
        while any(self.pressed()) and time.ticks_diff(time.ticks_ms(), t) < 3000:
            pass
        time.sleep_ms(60)
        rnd.clear()

    # -- screens -----------------------------------------------------------------------
    def draw(self, fb):
        fb.fill(WHITE)
        s = self.state
        mode = "Duel" if self.duel else "Solo"
        if s == "intro":
            ui.header(fb, "Reflex", mode)
            if self.duel:
                lines = ["Two players: one on each button.", "When the lights come on, press",
                         "yours first. Too early = point to", "the other player. First to %d wins." % WIN]
            else:
                lines = ["Wait for the LEDs to light up,", "then press any button as fast", "as you can. Don't jump the gun!"]
                best = self.ctx.state.get("reflex_best")
                if best:
                    lines.append("Your best: %d ms" % best)
            y = 30
            for ln in lines:
                ui.text_center(fb, ln, W // 2, y, "s14"); y += 18
            ui.hints(fb, "Solo/Duel", "start", "both: back")
            return
        if s == "wait":
            ui.header(fb, "Reflex", self.score_text() if self.duel else mode)
            ui.text_center(fb, "Wait for the", W // 2, 30, "c30")
            ui.text_center(fb, "lights...", W // 2, 64, "c30")
            ui.hints(fb, "", "", "hands ready!")
            self.wait_drawn = True
            return
        r = self.result or {}
        ui.header(fb, "Reflex", self.score_text() if self.duel else mode)
        if self.duel:
            if r.get("early") is not None:
                big, small = "False start!", "%s jumped the gun - point to %s" % (
                    self.side(r["early"]), self.side(1 - r["early"]))
            elif r.get("who") is None:
                big, small = "Nobody pressed", "no point"
            else:
                big, small = "%s wins!" % self.side(r["who"]), "%d ms" % r["ms"]
            if max(self.score) >= WIN:
                small = "MATCH to %s  %d - %d" % (self.side(0 if self.score[0] > self.score[1] else 1),
                                                  max(self.score), min(self.score))
            ui.text_center(fb, big, W // 2, 34, ui.fit(big, W - 10, ("c40", "c30", "b22")))
            ui.text_center(fb, small, W // 2, 84, "b16")
            ui.hints(fb, "", "", "any button: next round" if max(self.score) < WIN else "any button: new match")
            return
        if r.get("early") is not None:
            ui.text_center(fb, "Too soon!", W // 2, 34, "c40")
            ui.text_center(fb, "Wait for the LEDs to light", W // 2, 84, "s14")
        elif r.get("ms") is None:
            ui.text_center(fb, "Too slow", W // 2, 34, "c40")
            ui.text_center(fb, "Over 2 seconds - were you there?", W // 2, 84, "s14")
        else:
            ms = r["ms"]
            x = ui.text(fb, str(ms), 14, 28, "d84")
            ui.text(fb, "ms", x + 4, 60, "b22")
            ui.text_right(fb, rating(ms), W - 10, 32, "b22")
            if r.get("record"):
                ui.text_right(fb, "NEW BEST!", W - 10, 60, "b16")
            else:
                ui.text_right(fb, "best %d" % self.ctx.state.get("reflex_best", ms), W - 10, 60, "s14")
            if len(self.times) > 1:
                avg = sum(self.times) // len(self.times)
                ui.text_right(fb, "avg %d of %d" % (avg, len(self.times)), W - 10, 80, "s14")
        ui.hints(fb, "stop", "again")

    def side(self, i):
        return ("Left", "Right")[i]

    def score_text(self):
        return "Left %d - %d Right" % tuple(self.score)
