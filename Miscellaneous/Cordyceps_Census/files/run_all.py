"""Runs the whole solution. Put Cordyceps_Census.csv in this folder first."""
import os, subprocess, sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def run(*args):
    print('==', ' '.join(args), flush=True)
    subprocess.run([sys.executable, *args], check=True)

run('c.py', 'Cordyceps_Census.csv', 'r1.csv')      # sudoku, dispatch, layer 1
for n in range(1, 55):
    if n == 36:
        run('lang.py')                             # helper needed by s36.py
    run('s%d.py' % n)
    run('dec.py', str(n + 1))                      # open the next layer
print(open('r55.csv', encoding='utf-8').read())
