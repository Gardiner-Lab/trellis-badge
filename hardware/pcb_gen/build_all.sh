#!/usr/bin/env bash
# Full pipeline: generate -> autoroute -> clean up -> DRC -> JLCPCB outputs.
# Usage (Git Bash):  ./build_all.sh            (add SKIP_ROUTE=1 to reuse work.ses)
set -euo pipefail
cd "$(dirname "$0")"
KP="${KP:-$LOCALAPPDATA/Programs/KiCad/10.0/bin}"
PY="$KP/python.exe"; CLI="$KP/kicad-cli.exe"
OUT=../pcb; B=$OUT/hackstet_badge.kicad_pcb
mkdir -p $OUT

"$PY" gen_board.py "$(cd $OUT && pwd -W)/hackstet_badge.kicad_pcb"
"$PY" write_pro.py $OUT/hackstet_badge.kicad_pro
"$PY" route.py export $B work.dsn
# inner layers are planes: keep signal routing off them
sed -i -e '/(layer In[12].Cu/{n;s/(type signal)/(type power)/}' work.dsn
if [ "${SKIP_ROUTE:-0}" != 1 ]; then
  # Freerouting CLI (https://github.com/freerouting/freerouting): set FREEROUTING to its path
  FR="${FREEROUTING:-../tools/fr/freerouting-cli.exe}"
  "$FR" -de work.dsn -do work.ses -mp 40 2>&1 | grep -E "pass #|completed|unrouted" | tail -4
fi
"$PY" route.py import $B work.ses $B
"$PY" fixzones.py $B
"$PY" stitch.py $B
"$PY" fixu2.py $B
"$PY" fixfrag.py $B
"$PY" add_art.py $B
"$CLI" pcb drc --format json --severity-all --exit-code-violations -o drc_final.json $B
"$PY" export_fab.py $B
