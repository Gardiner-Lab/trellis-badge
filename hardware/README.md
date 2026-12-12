# Hardware

| Folder | What |
|---|---|
| [`pcb/`](pcb) | **Board v1.2: order this one.** KiCad board, Gerbers (`hackstet_badge_gerbers_jlcpcb.zip`), JLCPCB BOM and placement (CPL) files, 3D renders. Details and changes vs. the original schematic in [`pcb/README.md`](pcb/README.md). |
| [`pcb_gen/`](pcb_gen) | Python scripts (KiCad API) that generate, route and export the board. |
| [`original_design/`](original_design) | The schematic (PDF) and BOM the board was generated from. |
| [`art/`](art) | Icons printed on the front silkscreen. |
| [`archive/pcb_v1.1/`](archive/pcb_v1.1) | Previous version, kept for reference. It used Alps SKRK buttons, which JLCPCB flagged as a weak-joint risk; v1.2 uses XKB TS-1187A buttons. |

Ordering: [docs/01-ordering.md](../docs/01-ordering.md). Pins, power and battery options:
[docs/06-hardware-reference.md](../docs/06-hardware-reference.md).

## Credit

The circuit is based on the **eInk Badge** by Pablo Trujillo Juan
([Hackster](https://www.hackster.io/pablotrujillojuan/eink-badge-ca154f),
[Hackaday.io](https://hackaday.io/project/203217-eink-badge)). The original schematic and BOM are in
[`original_design/`](original_design). Changes from it:
- a new 4-layer layout generated from the schematic by script,
- the black/white GDEY029T94 (SSD1680) display instead of the original four-colour GDEY029F51,
- added ESD protection, a reset button, extra decoupling and SWD test pads (listed in [`pcb/README.md`](pcb/README.md)).

## Licence

The changes and additions made for Trellis Badge are licensed under the CERN Open Hardware Licence
Version 2 - Permissive ([LICENSE](LICENSE)). The original eInk Badge design remains the work of its author;
see [`original_design/README.md`](original_design/README.md).
