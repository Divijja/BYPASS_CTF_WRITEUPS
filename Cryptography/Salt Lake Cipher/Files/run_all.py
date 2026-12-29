"""Runs the whole solution in order. Put Salt_Lake_Cipher.json in this folder first."""
import os, subprocess, sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs('archive', exist_ok=True)

def run(*args):
    print('==', args[-1], flush=True)
    subprocess.run([sys.executable, *args], check=True)

stage1 = ['s%d.py' % i for i in range(1, 45)] + ['unseal.py']
stage2 = ['fc.py', 'pk.py']
stage3 = ['f1a.py', 'f1b.py', 'f2a.py', 'f2b.py'] + ['f%d.py' % i for i in range(3, 19)]
for script in stage1 + stage2 + stage3:
    run(script)
run('-c', 'from ac import *; show(19)')
