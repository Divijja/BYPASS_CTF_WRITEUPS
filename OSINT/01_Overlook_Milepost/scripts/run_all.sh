#!/bin/sh
# put Overlook_Milepost.png in this folder, then run
set -e
python3 00_stage0.py          # PNG tEXt -> charts -> token -> notebook page 1
for i in $(seq 1 19); do python3 page$i.py; done   # page N puzzle -> unlocks page N+1; page 20 = flag
cat n20.txt
