# Trellis Badge – PCB v1.2

Based on the [eInk Badge by Pablo Trujillo Juan](https://www.hackster.io/pablotrujillojuan/eink-badge-ca154f).
Generated from its schematic and BOM (`../original_design/eink_badge_schematic.pdf` + `eink_badge_bom.csv`) by the scripts in
`../pcb_gen/` (rebuild: `cd ../pcb_gen && ./build_all.sh`, see `docs/07-developing.md`).
Step-by-step ordering instructions: [`docs/01-ordering.md`](../../docs/01-ordering.md).

## Order at JLCPCB
* Upload `hackstet_badge_gerbers_jlcpcb.zip`
* Layers **4**, thickness 1.6 mm, everything else default (min track 0.127 mm, min via 0.45/0.2 mm – standard 4-layer process).
* Assembly (optional): `hackstet_badge_bom_jlcpcb.csv` + `hackstet_badge_cpl_jlcpcb.csv`, **both sides** (SW3, SW4, D1, D5 are on the front).
  Check part rotations in JLC's placement preview.

## Board
* 86 × 56 mm, 4 layers: F.Cu signal / In1 GND plane / In2 +3V3 plane / B.Cu signal, GND pour + stitching vias on outer layers.
* Front: 2.9" e-paper (79 × 36.7 mm, e.g. GDEY029T94) in the silkscreen window, buttons A/B and two LEDs below.
* Back: everything else. J2 (FPC) at the right edge – the display FPC wraps around that edge.
* Two 3.2 mm lanyard holes at the top corners, plus a 13 × 3 mm badge-clip slot at top centre
  (2.8 mm of board above it). Size/position: `SLOT_*` in `pcb_gen/gen_board.py`.
* Silkscreen: "Trellis Badge" and "v1.2" in the strip above the display (either side of the clip slot), and
  "Trellis Badge v1.2" on the back. No artwork. `pcb_gen/add_art.py` can still print 1-bit `.bit` icons
  in that strip (list them in `ICONS`); `pcb_gen/retitle_front.py` changes the front text without touching
  copper. Earlier boards (including the first batch) carried the lab's icons and the old name.
* Previews: `render_top.png`, `render_bottom.png`.

## Changes vs. the original schematic (please copy into your .kicad_sch)
| Ref | Part | Connection | Why |
|---|---|---|---|
| U4 | USBLC6-2SC6 (C7519) | pins 1,6 = USB D+ (connector side), 3,4 = D−, 5 = +5V, 2 = GND | ESD protection on the USB port |
| SW2 | TS-1187A switch (C318884) | RUN ↔ GND | reset button (the schematic numbering skipped SW2) |
| SW1–SW4 | XKB TS-1187A-B-A-B (C318884), 5.1 × 5.1 mm | footprint `SW_Push_1P1T_XKB_TS-1187A` | v1.2: replaces Alps SKRK (C115357), whose domed bottom JLC flagged as a weak-joint risk |
| C23 | 10 µF 0805 | +3V3 ↔ GND at U3 output | AMS1117 is unstable with only 2 × 1 µF |
| C24 | 10 µF 0805 | +5V ↔ GND at U3 input | input bulk |
| C25, C26, C27 | 100 nF 0603 | +3V3 ↔ GND at IOVDD pins 10, 42, 49 | one 100 nF per IOVDD pin (RP2040 hardware design guide) |
| C28 | 100 nF 0603 | +1V1 ↔ GND at DVDD pin 50 | one 100 nF per DVDD pin |
| TP1–TP4 | 1 mm test pads | SWCLK, SWDIO, GND, +3V3 | SWD debug / recovery |

## BOM lines still missing an LCSC number
MBR0530 (SOD-123), Si1308EDL (SOT-323), 47 µH FNR4030S inductor, 4.7 µF/25 V 0402, 2.2 Ω 0402 – pick them in JLC's parts library.

## Things to double-check
* Netlist was transcribed by hand from the PDF – see `NETS` in `pcb_gen/gen_board.py`. EPD CS is on GPIO16 (as drawn).
* Layout is auto-routed (Freerouting). DRC-clean, but worth a look in KiCad before ordering.
