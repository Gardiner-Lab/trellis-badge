"""Write hackstet_badge.kicad_pro with JLCPCB-friendly rules and net classes."""
import json
import sys

out = sys.argv[1]


def nc(name, track, clearance=0.15, prio=0):
    return {
        "name": name, "clearance": clearance, "track_width": track,
        "via_diameter": 0.6, "via_drill": 0.3,
        "diff_pair_width": 0.2, "diff_pair_gap": 0.2, "diff_pair_via_gap": 0.25,
        "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "wire_width": 6, "bus_width": 12, "line_style": 0,
        "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
        "priority": prio,
    }


pro = {
    "board": {
        "design_settings": {
            "defaults": {"silk_text_size_h": 0.8, "silk_text_size_v": 0.8, "silk_text_thickness": 0.15},
            "rules": {
                "min_clearance": 0.127,
                "min_track_width": 0.127,
                "min_via_diameter": 0.45,
                "min_via_annular_width": 0.1,
                "min_through_hole_diameter": 0.2,
                "min_hole_clearance": 0.15,
                "min_hole_to_hole": 0.25,
                "min_copper_edge_clearance": 0.3,
                "min_silk_clearance": 0.0,
                "min_text_height": 0.6,
                "min_text_thickness": 0.1,
                "solder_mask_to_copper_clearance": 0.0,
                "min_microvia_diameter": 0.2,
                "min_microvia_drill": 0.1,
                "allow_blind_buried_vias": False,
                "allow_microvias": False,
            },
            "rule_severities": {
                "silk_over_copper": "ignore",
                "silk_overlap": "ignore",
                "silk_edge_clearance": "ignore",
                "lib_footprint_issues": "ignore",
                "lib_footprint_mismatch": "ignore",
            },
            "track_widths": [0.0, 0.2, 0.3, 0.4, 0.5],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}],
        }
    },
    "net_settings": {
        "classes": [
            nc("Default", 0.2, prio=2147483647),
            nc("HighCurrent", 0.4, prio=0),
            nc("Power", 0.25, prio=1),
        ],
        "meta": {"version": 4},
        "netclass_assignments": None,
        "netclass_patterns": [
            {"netclass": "Power", "pattern": p}
            for p in ["GND", "+3V3", "+1V1"]
        ] + [{"netclass": "HighCurrent", "pattern": p}
             for p in ["+5V", "SW_NODE", "PREVGH", "PREVGL", "NEG_PUMP", "RESE"]],
    },
    "meta": {"filename": out.replace("\\", "/").split("/")[-1], "version": 3},
}
with open(out, "w") as f:
    json.dump(pro, f, indent=2)
print("wrote", out)
