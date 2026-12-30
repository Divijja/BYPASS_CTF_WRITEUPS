"""Runs the solution in order:  python run_all.py <challenge.wav>
(s16.py, the last step, decrypts record 17 and prints the flag.)

out/a1.txt (answers to record 1) is supplied, because its solver is not included.
"""
import os, subprocess, sys

wav = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs('out', exist_ok=True)

def run(*args, **kw):
    print('==', args[0], flush=True)
    subprocess.run([sys.executable, *args], check=True, **kw)

run('solve.py', wav)                  # bursts -> token -> out/inner.wav
with open('b.txt', 'w') as f:
    run('dp2.py', stdout=f)           # DTMF symbols from (L-R)/2
run('fec.py')                         # Hamming + CRC -> dispatch string
run('arc.py')                         # record stream
for name in '2 3 4 5 6 7 8 9 9b 9c 10 11 11b 12 13 14 15 15b 16'.split():
    run('s%s.py' % name)
