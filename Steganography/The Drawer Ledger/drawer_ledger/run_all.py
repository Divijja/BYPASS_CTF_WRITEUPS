"""Runs the whole solution:  python run_all.py The_Drawer_Ledger.png   (numpy, pillow, ortools)"""
import os, subprocess, sys

png = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def run(*args):
    print('==', args[0], flush=True)
    subprocess.run([sys.executable, *args], check=True)

run('rank.py', png)          # duplicate-index planes
run('sym.py')                # per-colour permutations -> symbol map S.npy
run('decode.py')             # unmask the 208 square -> Xd.npy
run('payload.py')            # index rails -> payload_place_row.bin
run('stage2.py')             # Latin squares -> grids.json
run('stage4.py')             # runs stage3.py (transversal), then Reed-Muller -> flag
