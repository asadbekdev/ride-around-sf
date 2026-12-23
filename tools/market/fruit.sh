#!/bin/zsh
# tools/market/fruit.sh <work folder>: runs fruit.py until every kind is there. Blender's Metal shader cache sometimes crashes in the middle; what is finished stays.
cd ${0:h}/../..; W=${1:a}; B=/Applications/Blender.app/Contents/MacOS/Blender
for try in 1 2 3 4; do
  M=$(.venv/bin/python -c "
import re,json,os,sys
F=re.findall(r\"'(\w+)': \(\", open('tools/market/fruit.py').read().split('\nF = {')[1].split('\n}\n')[0]); j=sys.argv[1]+'/fruit.json'; d=json.load(open(j)) if os.path.exists(j) else {}; print(' '.join(f for f in F if f not in d))" $W); [[ -z $M ]] && { echo "all fruit made"; exit 0; }
  $B -b --python tools/market/fruit.py -- $W ${=M} > $W/log$try.txt 2>&1; grep -E "Error|Traceback" $W/log$try.txt | head -3
done; echo "still missing: $M"; exit 1
