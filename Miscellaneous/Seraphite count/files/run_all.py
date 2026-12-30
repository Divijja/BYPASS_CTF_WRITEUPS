"""Runs the whole solution:  python run_all.py Seraphite_Headcount.csv   (needs numpy)

solve.py solves the census and gives the first token; chain.py holds the decryption;
n1.py ... n20.py solve notes 1-20 in order, each opening the next note.
"""
import os, subprocess, sys

csv = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))

for i in range(1, 21):
    print('==', 'n%d' % i, flush=True)
    subprocess.run([sys.executable, 'n%d.py' % i, csv], check=True)

print('FLAG:', open('note21.json').read())
