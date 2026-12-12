# Trellis Badge firmware

A nametag first: whatever is on the e-ink when you unplug it stays there. Plug it into USB
(laptop or power bank) to use the apps: **Timer**, **Stopwatch**, **Counter**, **Status**, **Nametag**,
and three games at the end of the menu: **Reflex** (reaction time on the LEDs, solo or two-player duel),
**Echo** (memory: repeat the growing left/right light sequence) and **Drift** (puff a dandelion seed
through gaps in the stems; slow-motion, ~2 frames/s on e-ink; `tests/sim_drift.py` checks it's passable).

**Buttons:** L (left) = next, R (right) = select, **both** = back. Hold a button about 1 s for its second action;
the bottom line of each screen says what the buttons do. After 90 s idle it returns to the nametag.

## Set up your own nametag

```
pip install pillow mpremote
python badge_setup.py
```

1. **Nametags tab:** header, name, icon, photo (any picture: crop, brightness and dithering in the
   import window), and two text lines or a row of small icons. Add several and pick between them on the badge.
2. **Status messages tab:** the messages you can show in a black band on the nametag, plus
   **fill-in templates** such as `Back in {min} min` or `Gel running until {time}`. On the badge
   (Status app) pick a template, press L to add time (+5 min / +15 min; hold L for +30 min / +1 h),
   then R to put it on the nametag. Send to badge also sets the badge's clock, so `{time}` starts
   about 30 minutes from now; on a badge that hasn't been sent to since it was plugged in, it starts at 12:00.
3. **Timer & counter tab:** timer presets and counter labels.
4. Plug in the badge, pick the status to show, press **Send to badge**.

**Plug in a badge and its setup opens by itself:** the app copies the nametags, pictures, statuses
and settings from the badge into that badge's own folder, `Documents/TrellisBadge/badges/<name>`, and
opens it. Badges are recognised by their chip id, so each one always gets its own folder. If your copy on
the PC has edits you haven't sent yet, the app asks before replacing them. A badge with no nametags yet
leaves the open set as it is: set it up and press Send. **Load from badge** does the same on demand.

**On your own computer** you don't need this folder: the badge carries a copy of the setup app
(`/pc`), its fonts and the icon library (`/icons`). See `PC_SETUP.txt` (also on the badge):

```
pip install pillow mpremote pyserial
mpremote cp :pc/badge_setup.py :pc/badge_render.py .
python badge_setup.py
```

The first time a badge is plugged in, the app copies the fonts and icons it needs for the preview
into `Documents/TrellisBadge/.from_badge`. Installing or updating firmware still needs this full folder.

**A brand-new board:** hold BOOT while plugging it in, press **Flash MicroPython**, then
**Install / update firmware**.

## Files

| Path | What |
|---|---|
| `badge_setup.py` | the setup app (Windows/Mac/Linux, tkinter) |
| `device/` | everything that goes on the badge (`main.py` = app manager, `apps/`, `fonts/`, `img/`, `config.json`) |
| `tools/deploy.py` | copy `device/` onto a badge: `python tools/deploy.py COM12` |
| `tools/make_fonts.py` | rebuild `device/fonts/*.fnt` from Roboto (Apache 2.0) |
| `tools/badge_render.py` | PC copy of the nametag renderer used for the preview |
| `micropython/` | stock MicroPython for the RP2040 (Pico build, 2 MB flash) |
| `bringup_test.py` | hardware test for a freshly assembled board |
| `tests/` | screen dumps, preview/badge parity check, setup app smoke test |

If you change the nametag layout in `device/apps/nametag.py`, make the same change in `tools/badge_render.py`
and run `tests/test_render_parity.py` against fresh dumps from `tests/screens.py`.
