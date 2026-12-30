#!/bin/sh
# put Last_Light_Dispatch.pcap in this folder, then run
set -e
python3 r.py                  # pcap -> IPv4 defragmentation -> UDP payloads (u.pkl); prints LDC3 control msgs
python3 s.py                  # LDP3/LDA3 framing, CRC filter, dedupe, reassemble (a.pkl)
python3 d.py                  # pick the LDP3 part combination matching the anchor hash -> dispatch
python3 1.py                  # unlock record 1
python3 1b.py; python3 2b.py; python3 2c.py; python3 3b.py; python3 4a.py; python3 4b.py
for i in $(seq 5 54); do
  [ $i = 24 ] && python3 24a.py
  if [ $i = 35 ]; then python3 35a.py; else python3 ${i}b.py; fi
done
cat r55.bin
