import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for z in b.Zones():
    if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) or z.GetNetname() == "GND":
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
# drop tiny dangling stubs left by the router
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_TRACK" and t.GetLength() < pcbnew.FromMM(0.3):
        conn = b.GetConnectivity()
        if conn.TestTrackEndpointDangling(t, True) if hasattr(conn, "TestTrackEndpointDangling") else False:
            b.Remove(t); print("removed stub", t.GetNetname())
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("ok")
