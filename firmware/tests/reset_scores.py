# Clears the game best scores (Reflex, Echo, Drift) in /state.json; keeps everything else.
import json
try:
    s = json.load(open("/state.json"))
except Exception:
    s = {}
print("before:", s)
removed = {k: s.pop(k) for k in ("reflex_best", "echo_best", "drift_best") if k in s}
with open("/state.json", "w") as f:
    json.dump(s, f)
print("removed:", removed or "nothing (no scores saved yet)")
print("after:", s)
