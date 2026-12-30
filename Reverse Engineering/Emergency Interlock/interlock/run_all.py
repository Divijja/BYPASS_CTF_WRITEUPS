"""Runs the whole solution:  python run_all.py Emergency_Interlock.vcd

decode_token.py gets the token from the waveform; s1..s20 solve notes 1..20 in order.
Files a*.txt (answers), n*.json (opened notes) and the two WAVs are generated here.
"""
import os, subprocess, sys

vcd = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))

steps = ['decode_token'] + ['s%d' % i for i in range(1, 19)] + ['w', 's19', 's20']
for name in steps:
    print('==', name, flush=True)
    subprocess.run([sys.executable, name + '.py', vcd], check=True)

print('FLAG:', open('n21.json').read())
