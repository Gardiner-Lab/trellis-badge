# 4. The setup app

`firmware/badge_setup.py` is where people make their nametags. It runs on Windows, macOS and Linux
(Python with tkinter, which is included in the python.org installers).

![The setup app](images/setup_app.png)

The preview on the right is drawn with the badge's own fonts and layout code, so it matches the e-paper
pixel for pixel. Warnings below the preview say when text doesn't fit.

## Plug in and it loads

When a badge is plugged in (or is already plugged in when the app starts), the app copies what's on it:
its nametags, pictures, statuses and settings. They go into that badge's own folder,
`Documents/TrellisBadge/badges/<name>`, which the app then opens. Badges are recognised by their chip
ID, so each one always gets its own folder, even if it shows up on a different COM port.

If your copy on the computer has edits you haven't sent yet, the app asks before replacing them.
**Load from badge** does the same thing on demand.

## Making nametags

**Nametags tab.** A badge can hold several nametags; the one marked `*` is worn. The others can be picked
on the badge itself (Nametag app).

- **Header**: lab, group or project. Long headers switch to a smaller font automatically.
- **Name**: one or two lines, sized to fit.
- **Icon** (44 × 44): pick one from the library or **Import...** any picture.
- **Photo** (104 × 128): **Import photo...** opens a window to crop, zoom, set brightness and contrast, and
  choose a dithering style:
  - *Floyd-Steinberg* for photos of people
  - *Ordered* for smooth shading
  - *Threshold* for logos and line art

  Faces work best cropped to head and shoulders, against a plain background.
- **Bottom band**: two lines of text, a row of up to four small (32 × 32) icons, or nothing.

**Status messages tab.**
- **Fixed statuses** appear in a black band across the bottom of the nametag ("Do not disturb").
  They stay visible when the badge is unplugged.
- **Fill-in templates** contain `{min}` or `{time}`, e.g. `Back in {min} min` or `Gel running until {time}`.
  They're completed on the badge with the buttons (see [using the badge](05-using-the-badge.md#status)).
- The app checks every message fits on the nametag. For templates it checks the widest value it can be filled
  in with.

**Timer & counter tab.**
- **Timer presets:** e.g. `30s, 1, 5, 10, 1h` (a bare number means minutes).
- **Counter labels:** the names of the two tallies.
- **Idle timeout:** how long until the badge goes back to the nametag.
- **Alarm flash duration.**

Then choose **Status shown on the badge** and press **Send to badge**. Sending:
- copies the nametags and pictures,
- removes pictures the badge no longer uses,
- sets the worn nametag and status,
- sets the badge's clock, so `{time}` templates start from the real time,
- restarts the badge, about 3 seconds in all.

## On someone else's computer

Badge owners don't need this repository. Every badge with the firmware installed carries a copy of the
setup app (`/pc` on the badge) and instructions (`PC_SETUP.txt`):

```
pip install pillow mpremote pyserial
mpremote cp :pc/badge_setup.py :pc/badge_render.py .
python badge_setup.py
```

The second command copies the app off the plugged-in badge. The first time a badge is plugged in, the app
also copies the badge's fonts and icon library, so the preview works without the rest of the firmware.
(Flashing MicroPython and installing or updating firmware still need the full repository.)

## Where things are kept

| Path | What |
|---|---|
| `Documents/TrellisBadge/` | the default set the app opens with no badge connected |
| `Documents/TrellisBadge/badges/<name>/` | one folder per badge: `config.json` + `img/*.bit` |
| `Documents/TrellisBadge/badges.json` | which badge (chip ID) belongs to which folder |
| `Documents/TrellisBadge/.from_badge/` | fonts and icons copied from a badge (stand-alone use) |

A set is just a folder with `config.json` and the pictures it uses (`img/*.bit`, a 4-byte size header plus
1-bit pixels), so sets can be copied, backed up or opened with **File → Open badge set folder**.
