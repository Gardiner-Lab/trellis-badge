# The nametag: the home screen, and what stays on the e-ink when the badge is unplugged.
# Layout follows the lab badges: black company band, icon + name, a details band, photo on the right.
import ui
from ui import W, H, BLACK, WHITE
from app import App

BAND = 36   # bottom band (details / footer icons / status)
TOP = 26    # company band


def draw_badge(fb, b, status=""):
    fb.fill(WHITE)
    photo = ui.load_image(b.get("image"))
    lw = W - photo[0] if photo else W
    if photo:
        ui.image(fb, b["image"], lw, (H - photo[1]) // 2)

    # company band
    company = b.get("company", "")
    fb.fill_rect(0, 0, lw, TOP, BLACK)
    if company:
        f = ui.fit(company, lw - 8, ("b22", "b16", "s14"))
        ui.text_center(fb, company, lw // 2, (TOP - ui.font(f).h) // 2 + 1, f, WHITE)

    details = b.get("details") or []
    icons = b.get("footer_icons") or []
    has_band = bool(status or details or icons)
    mid_top, mid_bot = TOP, (H - BAND if has_band else H)

    # icon + name
    x0 = 6
    icon = ui.load_image(b.get("icon"))
    if icon:
        ui.image(fb, b["icon"], 6, mid_top + (mid_bot - mid_top - icon[1]) // 2)
        x0 = 6 + icon[0] + 6
    avail = lw - x0 - 6
    name = b.get("name", "")
    f = ui.fit(name, avail, ("c40", "c30", "b22"))
    if ui.width(name, f) <= avail:
        lines = [name]
    else:
        f = "b22"
        lines = ui.wrap(name, avail, f)[:2]
    fh = ui.font(f).h
    y = mid_top + (mid_bot - mid_top - fh * len(lines)) // 2
    for ln in lines:
        ui.text_center(fb, ln, x0 + avail // 2, y, f)
        y += fh

    # bottom band
    by = H - BAND
    if status:
        fb.fill_rect(0, by, lw, BAND, BLACK)
        f = ui.fit(status, lw - 8, ("b22", "b16"))
        if ui.width(status, f) <= lw - 8:
            ui.text_center(fb, status, lw // 2, by + (BAND - ui.font(f).h) // 2, f, WHITE)
        else:
            ls = ui.wrap(status, lw - 8, "s14")[:2]
            yy = by + (BAND - 17 * len(ls)) // 2
            for ln in ls:
                ui.text_center(fb, ln, lw // 2, yy, "s14", WHITE); yy += 17
    elif icons:
        fb.hline(0, by, lw, BLACK)
        n = len(icons)
        for i, p in enumerate(icons):
            cx = lw * (2 * i + 1) // (2 * n)
            ui.image(fb, p, cx - 16, by + 2)
    elif details:
        fb.hline(0, by, lw, BLACK)
        rows = details[:2]
        rh = BAND // 2
        for i, d in enumerate(rows):
            t = d[0] if isinstance(d, list) else d
            if i:
                fb.hline(0, by + rh * i, lw, BLACK)
            ui.text_center(fb, t, lw // 2, by + rh * i + 1, "s14")


class Nametag(App):
    name = "Nametag"
    desc = "Choose which badge to wear"

    def enter(self):
        self.i = self.ctx.state.get("badge", 0) % max(1, len(self.ctx.cfg["badges"]))
        self.dirty = True

    def event(self, ev):
        n = len(self.ctx.cfg["badges"])
        if ev == "L":
            self.i = (self.i + 1) % n; self.dirty = True
        elif ev == "LH":
            self.i = (self.i - 1) % n; self.dirty = True
        elif ev == "R":
            self.ctx.state["badge"] = self.i
            self.ctx.save()
            return "home"

    def draw(self, fb):
        badges = self.ctx.cfg["badges"]
        draw_badge(fb, badges[self.i], self.ctx.status_text())
        # small label over the photo so the preview stays readable
        lbl = "%d/%d  L next  R wear" % (self.i + 1, len(badges))
        w = ui.width(lbl, "s14") + 8
        fb.fill_rect(W - w, H - 19, w, 19, BLACK)
        ui.text(fb, lbl, W - w + 4, H - 18, "s14", WHITE)
