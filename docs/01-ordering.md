# 1. Ordering the parts

Each badge needs three things:

| Item | Where | Notes |
|---|---|---|
| Assembled circuit board | JLCPCB (files in `hardware/pcb/`) | all electronics, both sides |
| 2.9" e-paper panel, **GDEY029T94** | Good Display or a reseller | the bare panel with a 24-pin ribbon cable |
| Double-sided tape | any | thin foam tape or VHB to hold the panel on the board |

To wear it you also need a **badge clip** (the board has a 13 × 3 mm slot at the top centre) or a
**lanyard** (two 3.2 mm holes in the top corners). To set it up you need a **USB-C cable that carries data**:
some cheap cables only charge, and the badge won't show up on the computer with those.

## The circuit board (JLCPCB)

All files are in [`hardware/pcb/`](../hardware/pcb):

| File | Used for |
|---|---|
| `hackstet_badge_gerbers_jlcpcb.zip` | the bare board (Gerbers and drill files) |
| `hackstet_badge_bom_jlcpcb.csv` | bill of materials: which part goes where, with LCSC part numbers |
| `hackstet_badge_cpl_jlcpcb.csv` | component placement: position and rotation of each part |

Step by step on [jlcpcb.com](https://jlcpcb.com):

1. **Order now → Add Gerber file**, and upload `hackstet_badge_gerbers_jlcpcb.zip`. The board is detected as
   86 × 56 mm, 4 layers.
2. Board options:
   - **Layers: 4**, **thickness 1.6 mm**. Leave track and via settings at their defaults; the design uses the
     standard 4-layer process (min. track 0.127 mm, via 0.45/0.2 mm).
   - **Surface finish:** ENIG is the safer choice for the RP2040's fine-pitch (0.4 mm) package; lead-free HASL
     also works in most cases.
   - Colour and quantity as you like. Check the quote for the minimum quantity.
3. Switch on **PCB Assembly**:
   - **Assembly side: both sides.** The two buttons and two LEDs are on the front, everything else on the
     back. Two-sided assembly needs JLCPCB's *Standard* assembly service.
   - Tooling holes: let JLCPCB add them.
4. Upload the **BOM** and **CPL** files. Every line in the BOM has an LCSC part number. If a part is out of
   stock, pick an equivalent with the same value and footprint (e.g. any 100 nF 0603 capacitor). Don't
   substitute the RP2040, flash chip, crystal, USB-C connector or display connector (J2) unless the
   footprint is identical.
5. **Check the placement preview carefully** before confirming, especially the orientation of:
   - U2 (RP2040), U1 (flash), U3 (regulator) and U4 (USB protection): the pin-1 dot must match
   - D1 and D5 (LEDs) and D2–D4 (diodes): polarity
   - J1 (USB-C) and J2 (display connector): connector openings must face the board edge

   Rotate parts in the preview if they don't line up; JLCPCB applies your corrections.
6. Order. JLCPCB may also ask you to confirm part placements (DFM check) by email.

You can also order bare boards and solder them yourself, but the RP2040 is a 0.4 mm-pitch QFN with a
thermal pad, so assembled boards are strongly recommended.

## The e-paper display

Order the **GDEY029T94**: 2.9 inch, 296 × 128 pixels, black/white, SSD1680 controller, 24-pin 0.5 mm FPC
(ribbon cable). The panel outline is 79.0 × 36.7 mm, which matches the window on the front of the board.

- Buy the **bare panel**, not a "module" or "HAT" with its own driver board: the badge has the driver
  circuit on board and the ribbon cable plugs straight into it.
- Get the **black/white** panel. Three-colour (red or yellow) panels need different refresh commands and are
  not supported by this firmware.
- Panels from other sellers that are sold as "2.9 inch e-paper raw panel, 296x128, SSD1680, 24 pin"
  usually work, but GDEY029T94 is the one this board was designed and tested with.

Order one or two spare panels: the ribbon cable is fragile until the panel is taped down.

Next: [2. Attaching the display](02-assembly.md)
