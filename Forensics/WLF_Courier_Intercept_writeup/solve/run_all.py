"""Usage: python run_all.py path/to/WLF_Courier_Intercept.pcap"""
import os, subprocess, sys

pcap = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs('work', exist_ok=True)

scripts = ['decode'] + ['q%d' % i for i in range(1, 17)]
for name in scripts:
    for dep in ('pcap', 'chain', 'q1', name):
        with open(dep + '.py') as src, open(os.path.join('work', dep + '.py'), 'w') as dst:
            dst.write(src.read())
    print('[*] ' + name, flush=True)
    args = [sys.executable, '-I', name + '.py'] + ([pcap] if name == 'decode' else [])
    r = subprocess.run(args, cwd='work', capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)

with open(os.path.join('work', 'page17.json')) as f:
    print(f.read())
