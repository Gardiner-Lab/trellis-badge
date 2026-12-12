"""export DSN / import SES + zone fill, using KiCad's pcbnew.

  python route.py export <board.kicad_pcb> <out.dsn>
  python route.py import <board.kicad_pcb> <in.ses> <out.kicad_pcb>
"""
import sys

import pcbnew

cmd, brd = sys.argv[1], sys.argv[2]
board = pcbnew.LoadBoard(brd)
if cmd == "export":
    ok = pcbnew.ExportSpecctraDSN(board, sys.argv[3])
    print("export", ok)
elif cmd == "import":
    ok = pcbnew.ImportSpecctraSES(board, sys.argv[3])
    print("import", ok)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(sys.argv[4], board)
    print("saved", sys.argv[4])
elif cmd == "fill":
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(brd, board)
    print("filled")
