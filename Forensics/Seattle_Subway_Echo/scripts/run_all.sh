#!/bin/sh
# put Seattle_Subway_Echo.wav in this folder, then run
set -e
python3 i.py                  # parse RIFF chunks, dump PCM to a.npy
python3 s.py                  # 2x2 MIMO deconvolution -> token -> decrypt bDAT -> arc
python3 t.py arc              # split inner archive chunks (c_data.bin, c_ecAR.bin, c_ecOR.bin)
python3 dm.py                 # two-tone FSK demod -> base32 -> dispatch (CRC checked)
python3 1.py                  # unlock record 1 of the echo archive
for i in $(seq 1 18); do python3 ${i}b.py; done   # record N solved -> unlocks N+1; record 19 = flag
cat r19.bin
