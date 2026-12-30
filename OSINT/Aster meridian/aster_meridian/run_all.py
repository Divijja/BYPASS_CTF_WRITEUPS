"""Runs the whole solution:  python run_all.py <challenge.png>   (needs numpy, pillow, ortools)

digitise.py  reads the atlas and the six plates from the image
plates.py    places the plates with the survey distances and crops the numbered cells to o.png
             (the letters in o.png were read by eye; the result is DISPATCH below)
p1.py        record 1
auto.py      records 2-4 and 6-61 (solvers are in lib.py)
g5.py        record 5
"""
import os, shutil, subprocess, sys

DISPATCH = 'DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD'

png = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))
if png != os.path.abspath('m.png'):
    shutil.copy(png, 'm.png')
for f in os.listdir('.'):   # start clean: auto.py reuses records it has already opened
    if f.startswith(('r', 'ans')) and f.endswith(('.html', '.txt')):
        os.remove(f)

from dec import dec

def run(*args):
    print('==', *args, flush=True)
    subprocess.run([sys.executable, *args], check=True)

def open_record(k, prev):
    with open(f'r{k}.html', 'w', encoding='utf8') as f:
        f.write(dec(k, prev))

run('digitise.py')
run('plates.py')
open_record(1, DISPATCH)
run('p1.py', 'r1.html')
run('auto.py', '2', '4')
with open('ans4.txt', encoding='utf8') as f:
    open_record(5, f.read())
run('g5.py')
run('auto.py', '6', '61')
with open('r61.html', encoding='utf8') as f:
    print('FLAG:', f.read())
