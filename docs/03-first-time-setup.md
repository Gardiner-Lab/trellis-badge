# 3. First-time setup: MicroPython and the firmware

A newly assembled board has an empty flash chip. Setting it up takes three steps, all from the setup app:
flash MicroPython, install the Trellis firmware, then send nametags. Every later change is just **Send to badge**.

## Install the tools on your computer (once)

1. Install **Python 3.8 or newer** from [python.org](https://www.python.org/downloads/). On Windows, tick
   "Add python.exe to PATH" in the installer.
2. Download this repository (**Code → Download ZIP** on GitHub, then unzip, or `git clone`).
3. Install the three Python packages the app needs:
   ```
   pip install pillow mpremote pyserial
   ```
4. Start the setup app:
   ```
   cd firmware
   python badge_setup.py
   ```

## Flash MicroPython

1. Plug the badge into the computer with a **data** USB-C cable.
   - A board with empty flash starts in bootloader mode automatically: a USB drive called **RPI-RP2** appears.
   - Otherwise, hold the **BOOT** button (SW1, on the back) while plugging the badge in. Or, with the badge
     plugged in: hold BOOT, press and release **RESET** (SW2), then release BOOT.
2. In the setup app press **Flash MicroPython (new board)**. It copies `firmware/micropython/RPI_PICO-v1.25.0.uf2`
   onto the RPI-RP2 drive. (Dragging that file onto the drive by hand does the same.)
3. The drive disappears and the board restarts as a serial port (COM*n* on Windows, `/dev/ttyACM*` on Linux,
   `/dev/cu.usbmodem*` on macOS). The app's port list shows it: press **Find** if it doesn't.

## Optional: hardware test

With MicroPython on the board you can check the hardware before installing anything:

```
cd firmware
python -m mpremote run bringup_test.py
```

It blinks both LEDs, draws a test pattern on the display (about 3 seconds), then asks you to press the left
button (GP26) and the right button (GP29), and prints a pass/fail summary. All checks should pass. If the
display check fails, see [the display troubleshooting](02-assembly.md#if-the-display-stays-blank).

## Install the Trellis firmware

In the setup app press **Install / update firmware**. This copies `firmware/device/` (the app manager, apps,
fonts and icons) to the badge, plus a copy of the setup app and its instructions so the badge's future owner
can set it up from their own computer. A badge that has never had nametags gets a generic "Your Name"
nametag.

The same button updates a badge to a newer firmware version later. It keeps the badge's nametags, statuses,
counter values and game scores.

From the command line instead:
```
python tools/deploy.py            # finds the badge automatically, or: python tools/deploy.py COM5
```

## Send nametags

Make the nametags in the app and press **Send to badge**: see [4. The setup app](04-setup-app.md).

**Badges that don't have an owner yet:** send the example placeholder set. It shows a "New Group Member"
nametag telling the finder how to set the badge up:
```
python tests/send_set.py badge_sets/placeholder COM5
```
To make your own placeholder, edit `tools/make_placeholder_set.py` (it builds the set from a picture) or
open `badge_sets/placeholder` in the app and change it.

## Troubleshooting

| Problem | Fix |
|---|---|
| No RPI-RP2 drive and no serial port | Try another cable (many only charge). Try another USB port. |
| "failed to access COMx (it may be in use)" | Close other programs using the port: Thonny, Arduino IDE, a serial monitor, another copy of the setup app. |
| The badge shows an error screen | Details are in `/error.log` on the badge. Reinstall the firmware; if it persists, open an issue with the log. |
| The badge starts but ignores the buttons / you need the REPL | Hold **both** front buttons while plugging it in: *safe mode* skips the firmware. |
