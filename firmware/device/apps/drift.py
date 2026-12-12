# Drift: steer a dandelion seed through gaps between plant stems. Any button = a puff upward.
# The e-ink does ~2 frames/s (partial refresh ~0.41 s), so one manager loop = one game frame
# and the physics is tuned for that: slow, floaty, generous gaps.
import time, random
from array import array
from machine import Pin
import ui
from ui import W, H, BLACK, WHITE
from app import App

GROUND = 118          # y of the ground line
PX = 56               # seed's x position
R = 6                 # seed radius (collision)
STEM_W = 22
GRAV, PUFF, VMAX = 3, -8, 11  # small puffs, but able to sink fast enough for a lower gap
MAX_SHIFT = 28                # how far a gap may move from one clump to the next...
SHIFT_CAP = 40                # ...growing by 1 px per gap after score 20, up to this
                              # (44 occasionally made unreachable gaps; see tests/sim_drift.py --oracle)
SPACING_SQUEEZE = 20          # clumps come up to 20 px closer together after score 20


class Drift(App):
    name = "Drift"
    desc = "Blow a dandelion seed through grass"
    no_auto_full = True           # no flashing full refresh in the middle of a run

    def __init__(self, ctx):
        super().__init__(ctx)
        self.led2 = Pin(27, Pin.OUT)
        self.state = "intro"
        self.want_full = False

    @property
    def busy(self):
        return self.state == "play"

    def enter(self):
        self.state = "intro"
        self.dirty = True

    def summary(self):
        best = self.ctx.state.get("drift_best")
        return ("best %d" % best) if best else ""

    def start(self):
        self.y, self.vy = 50, 0
        self.score = 0
        self.stems = []           # [x, gap_top, gap_h, scored]
        self.next_x = W + 20
        self.puff = self.puffed = False
        self.frame = 0
        self.state = "play"
        self.dirty = True

    def speed(self):
        return min(16, 11 + self.score // 4)

    def gap_h(self):
        return max(46, 62 - self.score)

    # after score 20 speed and gap size are maxed out; it keeps getting harder through
    # bigger jumps between gaps and clumps coming closer together (both capped so it stays possible)
    def max_shift(self):
        return min(SHIFT_CAP, MAX_SHIFT + max(0, self.score - 20))

    def spacing(self):
        k = min(SPACING_SQUEEZE, max(0, self.score - 20))
        return random.randint(105 - k, 130 - k)

    def event(self, ev):
        if self.state == "play":
            self.puff = True
        elif self.state in ("intro", "over"):
            if ev in ("R", "RH") or (ev in ("L", "LH") and self.state == "intro"):
                self.start()
            elif ev in ("L", "LH"):
                self.state = "intro"; self.dirty = True

    def tick(self, now):
        if self.state != "play":
            return
        # one physics step per frame (the manager redraws after every tick while playing)
        self.frame += 1
        self.puffed = self.puff
        if self.puff:
            self.vy = PUFF; self.puff = False
        else:
            self.vy = min(VMAX, self.vy + GRAV)
        self.y += self.vy
        sp = self.speed()
        for s in self.stems:
            s[0] -= sp
        self.stems = [s for s in self.stems if s[0] > -STEM_W]
        self.next_x -= sp
        if self.next_x <= W:
            gh = self.gap_h()
            prev = self.stems[-1][1] + self.stems[-1][2] // 2 if self.stems else 60
            ms = self.max_shift()
            centre = random.randint(max(8 + gh // 2, prev - ms), min(GROUND - 8 - gh // 2, prev + ms))
            top = centre - gh // 2
            self.stems.append([self.next_x, top, gh, False])
            self.next_x += self.spacing()
        # collisions & scoring
        dead = self.y - R < 0 or self.y + R > GROUND
        for s in self.stems:
            x, top, gh, scored = s
            if x + 4 - R < PX < x + STEM_W - 4 + R:          # hitbox = the tall middle blade's width
                if self.y - R < top or self.y + R > top + gh:
                    dead = True
            if not scored and x + STEM_W < PX - R:
                s[3] = True
                self.score += 1
                self.led2.on(); time.sleep_ms(40); self.led2.off()
        if dead:
            self.game_over()
        self.dirty = True

    def game_over(self):
        self.state = "over"
        best = self.ctx.state.get("drift_best", 0)
        self.record = self.score > best
        if self.record:
            self.ctx.state["drift_best"] = self.score
            self.ctx.save(delay=True)
        self.want_full = True          # clean up ghosting from the run
        self.ctx.btn.clear()

    # -- drawing -------------------------------------------------------------------
    def draw_seed(self, fb, x, y, s=1):
        """Dandelion seed: fan of bristles (pappus) with tufted tips, thin beak, seed body.
        (x, y) = centre of the fan's hub; s = scale."""
        import math
        hub = y - 1 * s
        for i in range(9):                                     # bristles from -165 to -15 degrees
            a = math.radians(-165 + i * 150 / 8)
            ex = x + int(round(math.cos(a) * 8 * s))
            ey = hub + int(round(math.sin(a) * 8 * s))
            fb.line(x, hub, ex, ey, BLACK)
            fb.pixel(ex - 1, ey, BLACK); fb.pixel(ex + 1, ey, BLACK); fb.pixel(ex, ey - 1, BLACK)
        fb.vline(x, hub, 5 * s, BLACK)                         # beak
        fb.fill_rect(x - s, hub + 5 * s, 2 * s + 1, 4 * s, BLACK)   # seed (achene)

    def draw_wind(self, fb, x, y, s=1):
        """Puff streaks rising from below; (x, y) = top of the streaks, under the seed."""
        for dx, off, ln in ((-5, 3, 6), (0, 0, 9), (5, 2, 5)):     # dashed vertical lines
            xx = x + dx * s
            fb.vline(xx, y + off * s, ln * s, BLACK)
            fb.vline(xx, y + (off + ln + 3) * s, 3 * s, BLACK)

    def _blade(self, fb, base_x0, base_x1, tip_x, base_y, tip_y, lean):
        """One tapered grass blade as a filled polygon, with a white midrib."""
        h = tip_y - base_y                      # negative = grows up
        mid_y = base_y + h * 6 // 10
        w = base_x1 - base_x0
        pts = array("h", [base_x0, base_y,
                          base_x0 + w // 4 + lean, mid_y,
                          tip_x, tip_y,
                          base_x1 - w // 4 + lean, mid_y,
                          base_x1, base_y])
        fb.poly(0, 0, pts, BLACK, True)
        cx = (base_x0 + base_x1) // 2
        fb.line(cx, base_y, cx + lean, mid_y, WHITE)          # midrib
        fb.line(cx + lean, mid_y, (cx + lean + tip_x) // 2, (mid_y + tip_y) // 2, WHITE)

    def draw_stem(self, fb, x, top, gh):
        """A clump of grass growing up from the ground to the gap, and one hanging down above it."""
        bot = top + gh
        for base_y, tip_y in ((GROUND, bot), (0, top)):       # up from the ground / down from the top
            span = tip_y - base_y
            if abs(span) < 4:
                continue
            # side blades first (shorter, leaning out), then the tall middle blade on top
            self._blade(fb, x + 1, x + 8, x - 1, base_y, base_y + span * 55 // 100, -2)
            self._blade(fb, x + 14, x + 21, x + STEM_W + 1, base_y, base_y + span * 70 // 100, 2)
            self._blade(fb, x + 5, x + 17, x + 12, base_y, tip_y, 1)

    def draw(self, fb):
        fb.fill(WHITE)
        best = self.ctx.state.get("drift_best", 0)
        if self.state == "intro":
            ui.header(fb, "Drift", ("best %d" % best) if best else "")
            self.draw_seed(fb, 40, 62, 2)
            self.draw_wind(fb, 40, 82, 1)
            y = 34
            for ln in ("Blow the dandelion seed", "through the gaps in the grass.", "Any button = a puff of wind.",
                       "Slow-motion: about 2 frames/s!"):
                ui.text(fb, ln, 74, y, "s14"); y += 18
            ui.hints(fb, "start", "start", "both: back")
            return
        for s in self.stems:
            self.draw_stem(fb, s[0], s[1], s[2])
        fb.hline(0, GROUND, W, BLACK)
        for x in range(-(self.frame * self.speed()) % 12, W, 12):     # moving ground ticks
            fb.line(x, GROUND + 1, x + 5, H - 1, BLACK)
        self.draw_seed(fb, PX, int(self.y))
        if self.puffed:
            self.draw_wind(fb, PX, int(self.y) + 11)
        sc = str(self.score)
        w = ui.width(sc, "b22") + 10
        fb.fill_rect(W - w - 2, 2, w, 26, WHITE); fb.rect(W - w - 2, 2, w, 26, BLACK)
        ui.text(fb, sc, W - w + 3, 2, "b22")
        if self.state == "over":
            fb.fill_rect(40, 24, W - 80, 76, WHITE); fb.rect(40, 24, W - 80, 76, BLACK)
            fb.rect(42, 26, W - 84, 72, BLACK)
            ui.text_center(fb, "Snagged!", W // 2, 30, "c30")
            ui.text_center(fb, "%d gap%s" % (self.score, "" if self.score == 1 else "s"), W // 2, 64, "b16")
            ui.text_center(fb, "NEW BEST!" if self.record else "best %d" % best, W // 2, 80, "s14")
            ui.hints(fb, "rules", "play again", "both: back")
