# Echo: two-light memory game. Watch the left/right LED sequence, repeat it on the matching
# buttons. Every round adds one step and plays a bit faster. Best score is saved.
#   left LED D5 (GP28) = left button (GP26), right LED D1 (GP27) = right button (GP29)
import time, random
from machine import Pin
import ui
from ui import W, H, BLACK, WHITE
from app import App

TURN_TIMEOUT_MS = 5000


class Echo(App):
    name = "Echo"
    desc = "Memory game: repeat the lights"
    ack_blink = False            # the menu's press-blink would look like part of the sequence

    def __init__(self, ctx):
        super().__init__(ctx)
        self.led_pins = (Pin(28, Pin.OUT), Pin(27, Pin.OUT))
        self.state = "intro"
        self.seq = []
        self.pos = 0
        self.flash = None        # (side, until_ms) feedback while you enter the sequence
        self.watch_drawn = False
        self.last_press = 0

    @property
    def busy(self):
        return self.state in ("watch", "input")

    def enter(self):
        self.state = "intro"
        self.dirty = True

    def summary(self):
        best = self.ctx.state.get("echo_best")
        return ("best %d" % best) if best else ""

    def new_round(self):
        self.seq.append(random.randint(0, 1))
        self.pos = 0
        self.state = "watch"
        self.watch_drawn = False
        self.dirty = True

    def event(self, ev):
        s = self.state
        if s in ("intro", "over"):
            if ev in ("R", "RH"):
                self.seq = []
                self.new_round()
            elif ev in ("L", "LH") and s == "over":
                self.state = "intro"; self.dirty = True
        elif s == "input":
            side = 0 if ev in ("L", "LH") else 1
            now = time.ticks_ms()
            self.flash = (side, time.ticks_add(now, 250))
            self.last_press = now
            if side != self.seq[self.pos]:
                self.game_over()
                return
            self.pos += 1
            if self.pos == len(self.seq):
                self.state = "pause"          # short breath, then the next, longer sequence
                self.pause_until = time.ticks_add(now, 700)

    def game_over(self):
        self.score = len(self.seq) - 1
        best = self.ctx.state.get("echo_best", 0)
        self.record = self.score > best
        if self.record:
            self.ctx.state["echo_best"] = self.score
            self.ctx.save(delay=True)
        self.state = "over"
        self.dirty = True
        for _ in range(3):                    # "wrong" buzz: both LEDs blink
            for p in self.led_pins: p.on()
            time.sleep_ms(120)
            for p in self.led_pins: p.off()
            time.sleep_ms(100)
        self.ctx.btn.clear()

    def play_sequence(self):
        n = len(self.seq)
        on = max(220, 520 - n * 25)           # faster as it gets longer
        gap = max(120, 260 - n * 10)
        time.sleep_ms(500)
        for side in self.seq:
            self.led_pins[side].on(); time.sleep_ms(on)
            self.led_pins[side].off(); time.sleep_ms(gap)
        self.ctx.btn.clear()                  # ignore presses made while watching
        self.state = "input"
        self.last_press = time.ticks_ms()
        self.dirty = True

    def tick(self, now):
        if self.state == "watch" and self.watch_drawn:
            self.play_sequence()
        elif self.state == "pause" and time.ticks_diff(now, self.pause_until) >= 0:
            self.new_round()
        elif self.state == "input" and time.ticks_diff(now, self.last_press) > TURN_TIMEOUT_MS:
            self.game_over()

    def leds(self, now):
        if self.flash and time.ticks_diff(self.flash[1], now) > 0:
            return (self.flash[0] == 0, self.flash[0] == 1)
        if self.state in ("intro", "over", "input", "pause"):
            return (False, False)
        return None

    def draw(self, fb):
        fb.fill(WHITE)
        best = self.ctx.state.get("echo_best", 0)
        s = self.state
        right = ("best %d" % best) if best else ""
        if s == "intro":
            ui.header(fb, "Echo", right)
            y = 32
            for ln in ("Watch the two lights blink,", "then repeat the pattern:",
                       "left light = L button, right light = R.", "It grows one step every round."):
                ui.text_center(fb, ln, W // 2, y, "s14"); y += 18
            ui.hints(fb, "", "start", "both: back")
        elif s == "over":
            ui.header(fb, "Echo", right)
            ui.text_center(fb, "Game over", W // 2, 28, "c30")
            ui.text_center(fb, "You remembered %d" % self.score, W // 2, 64, "b22")
            if self.record:
                ui.text_center(fb, "NEW BEST!", W // 2, 89, "b16")
            ui.hints(fb, "rules", "play again", "both: back")
        else:
            ui.header(fb, "Echo  round %d" % len(self.seq), right)
            if s == "watch":
                ui.text_center(fb, "Watch...", W // 2, 40, "c40")
                ui.hints(fb, "", "", "eyes on the lights")
                self.watch_drawn = True
            else:
                ui.text_center(fb, "Your turn", W // 2, 30, "c40")
                ui.text_center(fb, "repeat %d step%s" % (len(self.seq), "" if len(self.seq) == 1 else "s"),
                               W // 2, 80, "b16")
                ui.hints(fb, "left", "right", "")
