# 6. Hardware reference

Board v1.2: 86 × 56 mm, 1.6 mm, 4 layers (signal / GND plane / 3.3 V plane / signal). The schematic
the board was built from is [`hardware/original_design/eink_badge_schematic.pdf`](../hardware/original_design/eink_badge_schematic.pdf);
[`hardware/pcb/README.md`](../hardware/pcb/README.md) lists the parts added on top of it (ESD protection,
reset button, extra decoupling, test pads).

## Main parts

| Ref | Part | Job |
|---|---|---|
| U2 | RP2040 | microcontroller (dual Cortex-M0+, 133 MHz), USB |
| U1 | W25Q16JV, 2 MB flash | MicroPython + files |
| Y1 | 12 MHz crystal | clock |
| U3 | AMS1117-3.3 | 5 V (USB) → 3.3 V regulator |
| U4 | USBLC6-2SC6 | ESD protection on the USB data lines |
| J1 | USB-C receptacle | power and data (5.1 kΩ CC resistors: works with C-to-C and A-to-C cables) |
| J2 | 24-pin 0.5 mm FPC connector | e-paper panel |
| Q1, L1, D2–D4 | boost and charge pump | the e-paper's high-voltage gate supplies |
| SW1 / SW2 | BOOT / RESET (back) | bootloader entry / restart |
| SW3 / SW4 | front buttons A (left) / B (right) | user input |
| D5 / D1 | LEDs (front, left / right) | user output |

## RP2040 pin map

| GPIO | Use | Notes |
|---|---|---|
| GP12 | EPD DC | data/command |
| GP13 | EPD RST | reset |
| GP14 | EPD BUSY | high while the panel is refreshing |
| GP16 | EPD CS | chip select |
| GP18 | EPD SCK | SPI0 |
| GP19 | EPD MOSI (SDI) | SPI0 |
| GP26 | Button A, left (SW3) | to 3.3 V when pressed; 4.7 kΩ pull-down: **active high** |
| GP29 | Button B, right (SW4) | to 3.3 V when pressed; 4.7 kΩ pull-down: **active high** |
| GP28 | LED D5, left | active high |
| GP27 | LED D1, right | active high |

All other GPIOs are unused and not broken out. The four ADC-capable pins (GP26–GP29) are all taken by the
buttons and LEDs.

**Display:** GDEY029T94, SSD1680 controller, 296 × 128. Full refresh about 1.8 s; partial refresh about 0.4 s.
The firmware does partial refreshes inside the apps, with a full refresh every 150 partials (and always on
the nametag) to clear ghosting.

**Test pads** (back, labelled SWD): TP1 SWCLK, TP2 SWDIO, TP3 GND, TP4 3V3. A Raspberry Pi Debug Probe or
any CMSIS-DAP probe can reach the RP2040 through them, even if the flash is blank or corrupted.

## Power and batteries

There is **no battery connector and no charging circuit**. Power comes only from USB-C: 5 V → AMS1117 →
3.3 V. That fits the design: the e-paper keeps showing the nametag without power, so power is only needed
while using the apps. The firmware never sleeps while powered, drawing roughly 20–30 mA.

Ways to run it away from a computer:

1. **USB power bank** (no changes). Many power banks switch off below roughly 50–100 mA. Pick one with a
   low-current or "always on" mode (often sold for wearables or earbuds) and check it stays on.
2. **LiPo cell + "charger and 5 V boost" module**, soldered to the 5 V rail (the input side of C1, or pin 3 of
   U3) and GND. Charge it through the module's own USB port. Never connect a LiPo directly: a full cell is
   4.2 V, more than the 3.3 V parts can take, and too low to run the 5 V side properly.
3. **2 × AAA alkaline** (about 3.0 V) on the test pads TP4 (3V3) and TP3 (GND), through a switch. Never
   plug in USB while the batteries are connected: the regulator would push current into the cells. A
   series diode prevents that, at about 0.3 V. NiMH cells (2.4 V) are too low for the flash chip.

**Ideas for a future revision:** a LiPo charger (e.g. MCP73831) charging from USB-C, a JST battery
connector, load sharing so it runs from USB while charging, and a voltage divider to an ADC pin for a
battery gauge. One ADC pin would need to be freed up for the gauge.

## Mechanical

- Display window 79.0 × 36.7 mm on the front, 3.5 mm from the left edge and 7.5 mm from the top.
- Badge-clip slot 13 × 3 mm, top centre; two 3.2 mm lanyard holes in the top corners.
- USB-C at the bottom edge (on the back).
- KiCad 3D renders: `hardware/pcb/render_top.png`, `render_bottom.png`.
