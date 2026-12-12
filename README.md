# Trellis Badge

An e-ink name badge for science labs. Unplugged, it is a nametag: the 2.9" e-paper keeps showing your
name, photo and a status message ("Experiment running - please don't touch") with no battery at all.
Plug it into USB (a laptop or a power bank) and it becomes a lab tool with a countdown timer, stopwatch,
tally counter and status picker, plus three small games.

![Example nametags](docs/images/nametags.png)

People set up their own nametag (photos, text, statuses) with a desktop app, on Windows, macOS or
Linux. The badge carries a copy of that app, so nobody needs this repository to edit their badge.

| Front (display side) | Back (electronics) |
|---|---|
| ![PCB front](docs/images/pcb_front.png) | ![PCB back](docs/images/pcb_back.png) |

## What's on the badge

- **Nametag**: header band (lab or group), name, icon, a 104 × 128 photo, and two lines of text or a row of
  small icons. Keep several nametags on the badge and switch between them.
- **Status**: a message in a black band on the nametag. Pick a fixed one ("At the microscope") or fill in a
  template on the badge ("Gel running until 15:30").
- **Timer**: countdown with presets and an alarm that flashes the LEDs. It keeps running while you use other apps.
- **Stopwatch** with laps, and a **Counter** with two saved tallies (e.g. blue/white colonies).
- **Games**: Reflex (reaction time, solo or two-player), Echo (memory game on the two LEDs) and Drift
  (blow a dandelion seed through the grass).

Two buttons drive everything: **left = next**, **right = select**, **both = back**.

![Timer screens on the badge](docs/images/screens/timer.png)

Screenshots of every app: [docs/05-using-the-badge.md](docs/05-using-the-badge.md#screens).

## Build your own badges

| Step | Guide |
|---|---|
| 1. Order the boards (assembled by JLCPCB) and the e-paper displays | [docs/01-ordering.md](docs/01-ordering.md) |
| 2. Attach the display | [docs/02-assembly.md](docs/02-assembly.md) |
| 3. Flash MicroPython and install the firmware | [docs/03-first-time-setup.md](docs/03-first-time-setup.md) |
| 4. Make the nametags (setup app) | [docs/04-setup-app.md](docs/04-setup-app.md) |
| 5. Use the badge | [docs/05-using-the-badge.md](docs/05-using-the-badge.md) |
| Hardware reference (pins, power, batteries) | [docs/06-hardware-reference.md](docs/06-hardware-reference.md) |
| Changing the firmware, app or board | [docs/07-developing.md](docs/07-developing.md) |

**Time and skills:** ordering is uploading three files. Once the boards arrive, each badge takes about
10 minutes: plug in the display cable, tape the display down, and click through the setup app. No
soldering is needed if you order assembled boards.

## Repository layout

```
firmware/          everything that runs on the badge, plus the PC setup app
  badge_setup.py     setup app (nametags, photos, statuses; flashing; installing)
  device/            files copied onto the badge (MicroPython)
  micropython/       MicroPython 1.25 for the RP2040
  badge_sets/        example nametag sets (placeholder for unassigned badges)
  tools/             deploy, PC preview renderer, font builder
  tests/             PC tests and on-badge test scripts
  bringup_test.py    hardware test for a freshly assembled board
hardware/          the circuit board (CERN-OHL-P)
  pcb/               v1.2: KiCad board, Gerbers, JLCPCB BOM + placement files, renders
  pcb_gen/           scripts that generate and route the board from the netlist
  original_design/   the original schematic (PDF) and BOM the board was made from
  art/               silkscreen icons
  archive/pcb_v1.1/  previous version (different buttons), for reference
docs/              build and user guides
```

## Status

The v1.2 board in `hardware/pcb/` has been built, and a batch of badges runs this firmware. The
firmware's PC-side tests run without hardware (`firmware/tests/`); on-badge scripts check the screens
and buttons.

Known limitations of this board revision:
- There is no battery or charger. Use USB power (a power bank works) when you need the apps; see
  [the hardware reference](docs/06-hardware-reference.md#power-and-batteries) for adding a battery.
- The back silkscreen still reads "hackstet badge v1.1"; the front says v1.2. The board is v1.2.

## Acknowledgements

The circuit is based on the **eInk Badge** by **Pablo Trujillo Juan**
([Hackster](https://www.hackster.io/pablotrujillojuan/eink-badge-ca154f),
[Hackaday.io](https://hackaday.io/project/203217-eink-badge)), a battery-less RP2040 e-paper badge. Its
schematic and BOM are in [`hardware/original_design/`](hardware/original_design). Trellis Badge redrew
the board from that schematic (4 layers, different display and layout), added ESD protection, a reset button,
extra decoupling and test pads, and replaced the Arduino firmware with its own MicroPython firmware and
setup app. See [`hardware/pcb/README.md`](hardware/pcb/README.md) for the circuit changes.

## Licences

- Software and firmware (`firmware/`, `docs/`): [MIT](LICENSE)
- Hardware (`hardware/`): [CERN-OHL-P v2](hardware/LICENSE) for the Trellis Badge changes and
  additions. The original eInk Badge files in `hardware/original_design/` remain their author's work
  (see [its README](hardware/original_design/README.md)).
- Included third-party work: MicroPython (MIT, `firmware/micropython/`); the badge fonts are rendered
  from Roboto and Roboto Condensed (Apache 2.0). The PCB was auto-routed with
  [Freerouting](https://github.com/freerouting/freerouting) (not included).
