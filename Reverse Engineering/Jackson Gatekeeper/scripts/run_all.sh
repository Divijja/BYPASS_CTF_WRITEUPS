#!/bin/bash
# usage: ./run_all.sh   (Jackson_Gatekeeper.bin must be in this folder)
set -e
cd "$(dirname "$0")"
for f in s n1 n2 n3 n4 n5 n6 n7 n8 n9 n10 n11 n12 n13 n14 n15 n16 n17 n18 n19 n20; do
  echo "=== $f"; python3 $f.py > $f.log
done
grep -o 'BYPASS_CTF{[^}]*}' n20.log
