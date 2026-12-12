"""Post-route fix-up: widen any track below the board's minimum width (Freerouting
stair-step fragments, e.g. a 0.1 mm XOUT sliver at U2) to the netclass default.
(The U2 pin-19 -> EP GND tie is pre-routed in gen_board.py.)
"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
ds = b.GetDesignSettings()
minw = ds.m_TrackMinWidth
defw = ds.m_NetSettings.GetDefaultNetclass().GetTrackWidth()
for tr in b.GetTracks():
    if tr.GetClass() == "PCB_TRACK" and tr.GetWidth() < minw:
        print("widen %s track %.3f -> %.3f mm" % (tr.GetNetname(), tr.GetWidth() / 1e6, defw / 1e6))
        tr.SetWidth(defw)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
