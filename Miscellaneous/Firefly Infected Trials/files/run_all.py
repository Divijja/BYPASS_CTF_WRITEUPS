"""Runs the whole solution:  python run_all.py Firefly_Infected_Trials.json   (needs numpy)

s2..s33     stage 1: the sealed pages (s2 also solves the first experiment)
restore.py  opens the archive with the token
t0.py       the dispatch (also the shared helpers for the record chain)
loom.py     record 1, Reversible Loom
t1..t19     the remaining record puzzles; t19 prints the flag
"""
import os, subprocess, sys

env = dict(os.environ, FIT_JSON=os.path.abspath(sys.argv[1]))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

steps = (['s%d' % i for i in range(2, 34)] + ['restore', 't0', 'loom', 't1', 't2', 't3', 't3b']
         + ['t%d' % i for i in range(4, 20)])
for name in steps:
    print('==', name, flush=True)
    subprocess.run([sys.executable, name + '.py'], check=True, env=env)
