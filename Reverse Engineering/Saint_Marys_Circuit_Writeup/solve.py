"""Run the whole Saint Mary's Circuit solve chain. Needs Python 3 and numpy.
Usage: python solve.py [path/to/Saint_Marys_Circuit.vcd]"""
import os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
scripts, out = os.path.join(here, 'scripts'), os.path.join(here, 'output')
vcd = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(here, 'Saint_Marys_Circuit.vcd')
os.makedirs(out, exist_ok=True)
for n in range(1, 22):   # never reuse results of an earlier run
    f = os.path.join(out, f'r{n}.bin')
    if os.path.exists(f): os.remove(f)
env = dict(os.environ, OUTD=out, PYTHONIOENCODING='utf-8')
def run(name, *args, expect):
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(scripts, name), *args], env=env, capture_output=True, encoding='utf-8')
    with open(os.path.join(out, name[:-3] + '.log'), 'w', encoding='utf-8') as f: f.write(r.stdout + r.stderr)
    if r.returncode or not os.path.exists(os.path.join(out, expect)):
        sys.exit(f'{name} failed, see output/{name[:-3]}.log\n{r.stderr[-1500:]}')
    print(f'{name:28s} ok  {time.time() - t:6.1f}s', flush=True)
run('stage1_outer_trace.py', vcd, os.path.join(out, 'stage2.vcd'), expect='stage2.vcd')
run('stage2_inner_trace.py', os.path.join(out, 'stage2.vcd'), out, expect='r1.bin')
for n in range(1, 21): run(f'record{n:02d}.py', expect=f'r{n + 1}.bin')
print('\nFLAG:', open(os.path.join(out, 'r21.bin'), 'rb').read().decode())
