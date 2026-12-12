"""Generate hackstet_badge.kicad_pcb from the netlist transcribed from eink_badge_sch PDF.

Run with KiCad's bundled python:
  "%LOCALAPPDATA%/Programs/KiCad/10.0/bin/python.exe" gen_board.py <out.kicad_pcb>
"""
import math
import os
import sys

import pcbnew


def _footprint_dir():
    """KiCad's footprint library: $KICAD_FOOTPRINT_DIR, else next to the running KiCad python."""
    env = os.environ.get("KICAD_FOOTPRINT_DIR") or os.environ.get("KICAD10_FOOTPRINT_DIR")
    if env:
        return env
    base = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))   # .../KiCad/10.0
    for cand in (os.path.join(base, "share", "kicad", "footprints"),            # Windows
                 "/usr/share/kicad/footprints",                                  # Linux
                 "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"):  # macOS
        if os.path.isdir(cand):
            return cand
    sys.exit("KiCad footprint library not found: set KICAD_FOOTPRINT_DIR")


FPDIR = _footprint_dir()
MM = pcbnew.FromMM
OX, OY = 100.0, 100.0          # board origin in sheet coords (mm)
W, H = 86.0, 56.0              # board size (mm)
CORNER_R = 3.0
# badge-clip slot (obround), top centre between the lanyard holes
SLOT_CX, SLOT_CY, SLOT_W, SLOT_H = 43.0, 4.3, 13.0, 3.0

# Display (2.9" e-paper, e.g. GDEY029T94: 79.0 x 36.7 mm) sits on the FRONT in this window
DISP = (3.5, 7.5, 3.5 + 79.0, 7.5 + 36.7)

# ---------------------------------------------------------------------------
# Parts: ref -> (footprint, value, LCSC#)
# ---------------------------------------------------------------------------
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
PARTS = {
    "C1": (C0603, "1u"), "C5": (C0603, "1u"), "C7": (C0603, "1u"),
    "C2": (C0603, "15p"), "C3": (C0603, "15p"),
    "C4": (C0603, "100n"), "C6": (C0603, "100n"), "C8": (C0603, "100n"),
    "C9": (C0603, "100n"), "C10": (C0603, "100n"),
    "C11": (C0805, "1u"), "C21": (C0805, "1u"),
    "C12": (C0402, "4.7uF/25V"), "C13": (C0402, "4.7uF/25V"),
    **{c: (C0402, "1uF/25V") for c in ["C14", "C15", "C16", "C17", "C18", "C19", "C20", "C22"]},
    "D1": ("LED_SMD:LED_0603_1608Metric", "LED"), "D5": ("LED_SMD:LED_0603_1608Metric", "LED"),
    "D2": ("Diode_SMD:D_SOD-123", "MBR0530"), "D3": ("Diode_SMD:D_SOD-123", "MBR0530"),
    "D4": ("Diode_SMD:D_SOD-123", "MBR0530"),
    "J1": ("Connector_USB:USB_C_Receptacle_G-Switch_GT-USB-7010ASV", "USB_C"),
    "J2": ("Connector_FFC-FPC:TE_2-1734839-4_1x24-1MP_P0.5mm_Horizontal", "Conn_01x24"),
    "L1": ("Inductor_SMD:L_Changjiang_FNR4030S", "47uH/500mA"),
    "Q1": ("Package_TO_SOT_SMD:SOT-323_SC-70", "Si1308EDL"),
    "R1": (R0603, "1k"), "R6": (R0603, "1k"), "R2": (R0603, "10k"), "R5": (R0603, "10k"),
    "R3": (R0603, "27"), "R4": (R0603, "27"),
    "R7": (R0402, "4k7"), "R12": (R0402, "4k7"), "R13": (R0402, "4k7"), "R14": (R0402, "4k7"),
    "R8": (R0603, "5k1"), "R9": (R0603, "5k1"),
    "R10": (R0402, "2R2"), "R11": (R0402, "1M"),
    "SW1": ("Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "BOOT"),
    "SW3": ("Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "SW_Push"),
    "SW4": ("Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "SW_Push"),
    "U1": ("Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "W25Q16JVSSIQ"),
    "U2": ("Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", "RP2040"),
    "U3": ("Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3"),
    "Y1": ("Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "12MHz"),
    # ---- v1.1 additions (not in the original schematic) ----
    "U4": ("Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6"),      # USB ESD protection
    "SW2": ("Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "RESET"),  # RUN -> GND
    "C23": (C0805, "10u"),   # AMS1117 output bulk (datasheet wants >=10uF)
    "C24": (C0805, "10u"),   # AMS1117 input bulk
    "C25": (C0603, "100n"), "C26": (C0603, "100n"), "C27": (C0603, "100n"),  # extra IOVDD decoupling
    "C28": (C0603, "100n"),  # DVDD pin 50
    "TP1": ("TestPoint:TestPoint_Pad_D1.0mm", "SWCLK"),
    "TP2": ("TestPoint:TestPoint_Pad_D1.0mm", "SWDIO"),
    "TP3": ("TestPoint:TestPoint_Pad_D1.0mm", "GND"),
    "TP4": ("TestPoint:TestPoint_Pad_D1.0mm", "3V3"),
}

# LCSC numbers, verified against lcsc.com product pages. Blank = pick one yourself.
LCSC_BY_VALUE = {
    ("100n", "C_0603_1608Metric"): "C14663", ("1u", "C_0603_1608Metric"): "C15849",
    ("15p", "C_0603_1608Metric"): "C1644", ("10u", "C_0805_2012Metric"): "C15850",
    ("1u", "C_0805_2012Metric"): "C28323", ("1uF/25V", "C_0402_1005Metric"): "C52923",
    ("10k", "R_0603_1608Metric"): "C25804", ("1k", "R_0603_1608Metric"): "C21190",
    ("5k1", "R_0603_1608Metric"): "C23186", ("27", "R_0603_1608Metric"): "C25190",
    ("4k7", "R_0402_1005Metric"): "C25900", ("1M", "R_0402_1005Metric"): "C26083",
    ("AMS1117-3.3", "SOT-223-3_TabPin2"): "C6186", ("RP2040", "QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm"): "C2040",
    ("USBLC6-2SC6", "SOT-23-6"): "C7519", ("LED", "LED_0603_1608Metric"): "C2286",
    ("W25Q16JVSSIQ", "SOIC-8_5.3x5.3mm_P1.27mm"): "C82317",
    ("12MHz", "Crystal_SMD_3225-4Pin_3.2x2.5mm"): "C524716",
    ("Conn_01x24", "TE_2-1734839-4_1x24-1MP_P0.5mm_Horizontal"): "C11092",
    ("USB_C", "USB_C_Receptacle_G-Switch_GT-USB-7010ASV"): "C2988369",  # G-Switch GT-USB-7010ASV (exact footprint match)
    # XKB TS-1187A-B-A-B, JLC basic part; flat base (the Alps SKRK C115357 used in v1.1 has a domed bottom JLC flags)
    ("SW_Push", "SW_Push_1P1T_XKB_TS-1187A"): "C318884", ("BOOT", "SW_Push_1P1T_XKB_TS-1187A"): "C318884",
    ("RESET", "SW_Push_1P1T_XKB_TS-1187A"): "C318884",
    # found in the JLCPCB parts library (in stock at time of lookup)
    ("MBR0530", "D_SOD-123"): "C82046",                              # onsemi MBR0530T1G
    ("Si1308EDL", "SOT-323_SC-70"): "C469327",                       # Vishay SI1308EDL-T1-GE3
    ("47uH/500mA", "L_Changjiang_FNR4030S"): "C167888",              # Changjiang FNR4030S470MT
    ("4.7uF/25V", "C_0402_1005Metric"): "C2858031",                  # Murata GRM155R61E475ME15D
    ("2R2", "R_0402_1005Metric"): "C20141291",                       # Yageo AC0402FR-7W2R2L
}

# ---------------------------------------------------------------------------
# Netlist (transcribed from the schematic PDF)
# ---------------------------------------------------------------------------
NETS = {
    "GND": ["J1.A1", "J1.B1", "J1.A12", "J1.B12", "J1.SH", "C1.2", "R8.2", "R9.2",
            "C2.2", "C3.2", "Y1.2", "Y1.4", "U2.19", "U2.57", "C5.2", "C6.2",
            "C7.2", "C8.2", "C9.2", "C10.2", "SW1.1", "C4.2", "U1.4", "U3.1",
            "C11.2", "C21.2", "R13.2", "R14.2", "R7.2", "R12.2", "C13.2", "D3.1",
            "R11.2", "R10.2", "C14.2", "J2.17", "J2.8", "J2.MP", "C15.2", "C16.2",
            "C17.2", "C18.2", "C19.2", "C20.2", "C22.2",
            "U4.2", "SW2.2", "TP3.1", "C23.2", "C24.2", "C25.2", "C26.2", "C27.2", "C28.2"],
    "+5V": ["J1.A4", "J1.B4", "J1.A9", "J1.B9", "C1.1", "U3.3", "U4.5", "C24.1"],
    "SWCLK": ["U2.24", "TP1.1"],
    "SWDIO": ["U2.25", "TP2.1"],
    "+3V3": ["U3.2", "C11.1", "C21.1", "R5.1", "U2.1", "U2.10", "U2.22", "U2.33",
             "U2.42", "U2.49", "U2.48", "U2.43", "U2.44", "C7.1", "C8.1", "C9.1",
             "C10.1", "R2.2", "U1.8", "C4.1", "SW3.2", "SW4.2", "L1.1", "C13.1",
             "J2.9", "J2.10", "C15.1", "C23.1", "C25.1", "C26.1", "C27.1", "TP4.1"],
    "+1V1": ["U2.45", "U2.23", "U2.50", "C5.1", "C6.1", "C28.1"],
    "CC1": ["J1.A5", "R8.1"],
    "CC2": ["J1.B5", "R9.1"],
    "USB_CONN_DP": ["J1.A6", "J1.B6", "R3.1", "U4.1", "U4.6"],
    "USB_CONN_DM": ["J1.A7", "J1.B7", "R4.1", "U4.3", "U4.4"],
    "USB_DP": ["R3.2", "U2.47"],
    "USB_DM": ["R4.2", "U2.46"],
    "RUN": ["R5.2", "U2.26", "SW2.1"],
    "FLASH_CS": ["U2.56", "U1.1", "R1.2", "R2.1"],
    "BOOT_SW": ["SW1.2", "R1.1"],
    "FLASH_SD0": ["U2.53", "U1.5"],
    "FLASH_SD1": ["U2.55", "U1.2"],
    "FLASH_SD2": ["U2.54", "U1.3"],
    "FLASH_SD3": ["U2.51", "U1.7"],
    "FLASH_SCLK": ["U2.52", "U1.6"],
    "XIN": ["U2.20", "Y1.3", "C2.1"],
    "XOUT": ["U2.21", "R6.2"],
    "XTAL_OUT": ["R6.1", "Y1.1", "C3.1"],
    "DC": ["U2.15", "J2.14"],
    "RES": ["U2.16", "J2.15"],
    "BUSY": ["U2.17", "J2.16"],
    "CS": ["U2.27", "J2.13"],
    "SCLK": ["U2.29", "J2.12"],
    "SDI": ["U2.30", "J2.11"],
    "PB2": ["U2.38", "SW3.1", "R13.1"],
    "PB1": ["U2.41", "SW4.1", "R14.1"],
    "LED2": ["U2.39", "D1.2"],
    "LED1": ["U2.40", "D5.2"],
    "LED2_K": ["D1.1", "R12.1"],
    "LED1_K": ["D5.1", "R7.1"],
    "GDR": ["J2.23", "Q1.1", "R11.1"],
    "RESE": ["J2.22", "Q1.2", "R10.1"],
    "SW_NODE": ["L1.2", "Q1.3", "C12.1", "D4.2"],
    "PREVGH": ["D4.1", "J2.4", "C22.1"],
    "NEG_PUMP": ["C12.2", "D2.1", "D3.2"],
    "PREVGL": ["D2.2", "J2.2", "C19.1"],
    "EPD_VCOM": ["J2.1", "C20.1"],
    "EPD_VSL": ["J2.3", "C18.1"],
    "EPD_VSH1": ["J2.5", "C17.1"],
    "EPD_VDD": ["J2.7", "C16.1"],
    "EPD_VSH2": ["J2.20", "C14.1"],
}
POWER_NETS = ["GND", "+5V", "+3V3", "+1V1", "SW_NODE", "PREVGH", "PREVGL", "NEG_PUMP"]

# ---------------------------------------------------------------------------
# Placement: ref -> (x, y, rot_deg, side)   board coords (mm, origin top-left)
# side "F" = front (display side), "B" = back.
# ---------------------------------------------------------------------------
PLACE = {
    # Front: user interface strip under the display
    "SW3": (11.0, 50.0, 0, "F"),
    "SW4": (24.0, 50.0, 0, "F"),
    "D5": (66.0, 50.0, 0, "F"),
    "D1": (74.0, 50.0, 0, "F"),
    # Back
    "U2": (43.0, 27.0, 0, "B"),
    "U1": (43.0, 13.0, 0, "B"),
    "J1": (43.0, H - 3.73, 0, "B"),
    "U3": (58.0, 44.0, 0, "B"),
    "J2": (81.0, 27.0, None, "B"),  # rotation solved so FPC mouth faces right edge
    "SW1": (57.0, 8.5, 0, "B"),   # 5.1 mm switch: keep clear of R1
}


def load_fp(ref):
    lib, name = PARTS[ref][0].split(":")
    fp = pcbnew.FootprintLoad(f"{FPDIR}\\{lib}.pretty", name)
    fp.SetReference(ref)
    fp.SetValue(PARTS[ref][1])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def v(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def main(out):
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    # JLCPCB 4-layer capabilities (comfortable margins)
    ds.m_TrackMinWidth = MM(0.127)
    ds.m_MinClearance = MM(0.127)
    ds.m_ViasMinSize = MM(0.45)
    ds.m_MinThroughDrill = MM(0.2)
    ds.m_HoleClearance = MM(0.15)
    ds.m_CopperEdgeClearance = MM(0.3)

    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.15))
    nc.SetTrackWidth(MM(0.2))
    nc.SetViaDiameter(MM(0.6))
    nc.SetViaDrill(MM(0.3))

    # nets
    netobj = {}
    for name in NETS:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        netobj[name] = n
    pin2net = {}
    for name, pins in NETS.items():
        for p in pins:
            assert p not in pin2net, f"pin {p} in two nets"
            pin2net[p] = name

    fps = {}
    for ref in PARTS:
        fp = load_fp(ref)
        board.Add(fp)
        fps[ref] = fp
        for pad in fp.Pads():
            key = f"{ref}.{pad.GetNumber()}"
            if key in pin2net:
                pad.SetNet(netobj[pin2net[key]])
    # every netlist pin must exist on a footprint
    have = {f"{r}.{p.GetNumber()}" for r, f in fps.items() for p in f.Pads()}
    missing = [p for p in pin2net if p not in have]
    assert not missing, missing

    def put(ref, x, y, rot, side):
        fp = fps[ref]
        fp.SetPosition(v(x, y))
        fp.SetOrientationDegrees(rot)
        if side == "B" and not fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

    # J2: choose rotation so the connector mouth (MP side) points to +x (right board edge), evaluated after the flip to the back
    for rot in (0, 90, 180, 270):
        put("J2", *PLACE["J2"][:2], rot, "B")  # solve on the back side: flipping mirrors x
        fp = fps["J2"]
        sig = [p.GetPosition() for p in fp.Pads() if p.GetNumber() != "MP"]
        mp = [p.GetPosition() for p in fp.Pads() if p.GetNumber() == "MP"]
        sx = sum(p.x for p in sig) / len(sig); mx = sum(p.x for p in mp) / len(mp)
        if mx - sx > MM(1):
            PLACE["J2"] = (PLACE["J2"][0], PLACE["J2"][1], rot, "B")
            break
    for ref, (x, y, rot, side) in PLACE.items():
        put(ref, x, y, rot, side)

    def padpos(ref, num):
        for p in fps[ref].Pads():
            if p.GetNumber() == num:
                return (p.GetPosition().x / 1e6 - OX, p.GetPosition().y / 1e6 - OY)
        raise KeyError(ref + num)

    def near(ref, anchor_ref, anchor_pad, dist, center=None, rot=None, side="B"):
        """Place `ref` `dist` mm outward from a pad, away from `center`."""
        ax, ay = padpos(anchor_ref, anchor_pad)
        cx, cy = center if center else (PLACE[anchor_ref][0], PLACE[anchor_ref][1])
        dx, dy = ax - cx, ay - cy
        n = math.hypot(dx, dy) or 1
        if rot is None:
            rot = 90 if abs(dx) > abs(dy) else 0
        put(ref, ax + dx / n * dist, ay + dy / n * dist, rot, side)

    # RP2040 decoupling, each right next to its supply pin
    # ring of caps around U2 (U2 at 43,27; pads: right x=46.4, left x=39.6, top y=23.6, bottom y=30.4)
    put("C8", 48.7, 24.0, 90, "B")    # IOVDD pin 1
    put("C25", 48.7, 28.0, 90, "B")   # IOVDD pin 10
    put("C26", 37.3, 24.4, 90, "B")   # IOVDD pin 42
    put("C10", 37.3, 28.0, 90, "B")   # IOVDD pin 33
    put("C7", 38.4, 21.0, 0, "B")     # VREG_IN pin 44
    put("C5", 41.6, 21.0, 0, "B")     # VREG_VOUT pin 45
    put("C27", 44.8, 21.0, 0, "B")    # IOVDD pin 49
    put("C28", 48.0, 21.0, 0, "B")    # DVDD pin 50
    put("C6", 41.0, 33.0, 90, "B")    # DVDD pin 23
    put("C9", 38.8, 33.0, 90, "B")    # IOVDD pin 22
    put("R5", 36.5, 31.0, 0, "B")
    # crystal network tight under XIN/XOUT (pins 20/21)
    put("Y1", 43.0, 37.0, 0, "B")
    put("R6", 44.8, 33.0, 90, "B")
    put("C2", 39.0, 37.0, 90, "B")
    put("C3", 47.0, 37.0, 90, "B")
    # USB + ESD
    put("R3", 41.0, 41.0, 90, "B")
    put("R4", 45.0, 41.0, 90, "B")
    put("U4", 43.0, 44.6, 0, "B")
    put("R8", 35.0, 46.0, 90, "B")
    put("R9", 51.0, 46.0, 90, "B")
    put("C1", 51.0, 41.5, 90, "B")
    # LDO with bulk caps
    put("C24", 54.5, 38.6, 90, "B")
    put("C11", 64.5, 41.5, 90, "B")
    put("C21", 64.5, 46.5, 90, "B")
    put("C23", 67.6, 44.0, 90, "B")
    # reset button + SWD test pads
    put("SW2", 24.0, 8.5, 0, "B")
    for i, tp in enumerate(["TP1", "TP2", "TP3", "TP4"]):
        put(tp, 14.0 + i * 2.54, 33.0, 0, "B")
    # flash support
    put("C4", 49.0, 16.0, 90, "B")
    put("R2", 36.0, 8.0, 0, "B")
    put("R1", 51.0, 8.0, 0, "B")
    # button / LED resistors (back side, behind front parts)
    put("R13", 11.0, 46.0, 0, "B")
    put("R14", 24.0, 46.0, 0, "B")
    put("R7", 68.5, 50.0, 90, "B")
    put("R12", 76.5, 50.0, 90, "B")
    # e-paper boost / charge pump (back, left of J2)
    put("L1", 64.0, 11.0, 0, "B")
    put("C13", 60.5, 13.5, 90, "B")
    put("Q1", 64.0, 17.0, 0, "B")
    put("R10", 61.5, 20.0, 0, "B")
    put("R11", 66.5, 20.0, 0, "B")
    put("C12", 69.5, 12.0, 90, "B")
    put("D4", 70.0, 17.0, 0, "B")
    put("D2", 70.0, 5.5, 0, "B")
    put("D3", 70.0, 9.0, 0, "B")
    # EPD rail caps alongside J2
    for i, ref in enumerate(["C20", "C19", "C18", "C22", "C17", "C16", "C15", "C14"]):
        put(ref, 74.0, 21.0 + i * 1.8, 0, "B")
    put("C14", 74.0, 35.5, 0, "B")

    # pre-route: tie RP2040 TESTEN/GND (pin 19) straight into the exposed pad on B.Cu, so the
    # router can't box it in between the XIN via and the XOUT escape (happened in the v1.2 route)
    ax, ay = padpos("U2", "19")
    ep = [p for p in fps["U2"].Pads() if p.GetNumber() == "57"][0]
    ep_bottom = ep.GetBoundingBox().GetBottom() / 1e6 - OY
    tie = pcbnew.PCB_TRACK(board)
    tie.SetStart(v(ax, ay)); tie.SetEnd(v(ax, ep_bottom - 0.3))
    tie.SetWidth(MM(0.2)); tie.SetLayer(pcbnew.B_Cu); tie.SetNet(netobj["GND"])
    board.Add(tie)

    # board outline with rounded corners
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(*a)); s.SetEnd(v(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        board.Add(s)

    def arc(c, start, mid, end):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(v(*start), v(*mid), v(*end)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        board.Add(s)
    r = CORNER_R; k = r * (1 - math.sqrt(0.5))
    seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
    arc(None, (W - r, 0), (W - k, k), (W, r))
    arc(None, (W, H - r), (W - k, H - k), (W - r, H))
    arc(None, (r, H), (k, H - k), (0, H - r))
    arc(None, (0, r), (k, k), (r, 0))

    # lanyard holes (NPTH) - added as a footprint so they plot to the drill file
    for i, (hx, hy) in enumerate([(7.0, 3.6), (W - 7.0, 3.6)]):
        hole = pcbnew.FootprintLoad(f"{FPDIR}\\MountingHole.pretty", "MountingHole_3.2mm_M3")
        hole.SetReference(f"H{i+1}"); hole.SetValue("Lanyard")
        hole.SetPosition(v(hx, hy)); board.Add(hole)
        hole.SetBoardOnly(True); hole.SetExcludedFromBOM(True); hole.SetExcludedFromPosFiles(True)

    # badge-clip slot: SLOT_W x SLOT_H obround cut-out, top centre (plotted on Edge.Cuts -> routed by JLC)
    sx0, sx1, sy, sr = SLOT_CX - SLOT_W / 2 + SLOT_H / 2, SLOT_CX + SLOT_W / 2 - SLOT_H / 2, SLOT_CY, SLOT_H / 2
    seg((sx0, sy - sr), (sx1, sy - sr))
    seg((sx1, sy + sr), (sx0, sy + sr))
    arc(None, (sx1, sy - sr), (sx1 + sr, sy), (sx1, sy + sr))
    arc(None, (sx0, sy + sr), (sx0 - sr, sy), (sx0, sy - sr))

    # display outline on front silkscreen + front courtyard keep-out marker
    x0, y0, x1, y1 = DISP
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(*a)); s.SetEnd(v(*b)); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(0.15))
        board.Add(s)
    t = pcbnew.PCB_TEXT(board)
    t.SetText("2.9in e-paper display mounts here")
    t.SetPosition(v((x0 + x1) / 2, (y0 + y1) / 2)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.5), MM(1.5))); t.SetTextThickness(MM(0.2))
    board.Add(t)
    def label(s, x, y, side="F", size=1.0, rot=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s); t.SetPosition(v(x, y))
        t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
        t.SetMirrored(side == "B")
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(max(0.15, size * 0.15)))
        t.SetTextAngleDegrees(rot)
        board.Add(t)
    # front labels
    label("A", 11.0, 53.6); label("B", 24.0, 53.6)
    label("GP26", 11.0, 46.4, size=0.8); label("GP29", 24.0, 46.4, size=0.8)
    label("GP28", 66.0, 52.4, size=0.8); label("GP27", 74.0, 52.4, size=0.8)
    # name in the top strip, either side of the badge-clip slot (slot spans x 36.5..49.5)
    label("Trellis Badge", 22.5, 3.75, size=1.6)
    label("v1.2", 64.0, 3.75, size=1.6)
    # back labels
    label("FPC wraps around right edge to J2", 20.0, 24.5, "B", 0.8)
    label("BOOT", 57.0, 12.0, "B", 0.9); label("RESET", 24.0, 12.0, "B", 0.9)
    for i, s in enumerate(["CLK", "DIO", "GND", "3V3"]):
        label(s, 14.0 + i * 2.54, 35.0, "B", 0.7)
    label("SWD", 17.8, 30.6, "B", 0.9)
    label("USB-C 5V", 30.0, 53.5, "B", 0.9)

    # zones: GND on F, In1, B ; +3V3 on In2
    def zone(layer, netname, prio):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer); z.SetNet(netobj[netname]); z.SetAssignedPriority(prio)
        z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.3))
        ol = z.Outline(); ol.NewOutline()
        for (x, y) in [(0, 0), (W, 0), (W, H), (0, H)]:
            ol.Append(MM(OX + x), MM(OY + y))
        board.Add(z)
    zone(pcbnew.In1_Cu, "GND", 0)
    zone(pcbnew.In2_Cu, "+3V3", 0)
    zone(pcbnew.F_Cu, "GND", 0)
    zone(pcbnew.B_Cu, "GND", 0)

    # small silk ref text everywhere
    for fp in fps.values():
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        fp.Reference().SetTextThickness(MM(0.15))

    board.SetFileName(out)
    pcbnew.SaveBoard(out, board)
    print("saved", out, "J2 rot", PLACE["J2"][2])


if __name__ == "__main__":
    main(sys.argv[1])
