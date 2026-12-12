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

Licensed under the CERN Open Hardware Licence Version 2 - Permissive ([LICENSE](LICENSE)).
