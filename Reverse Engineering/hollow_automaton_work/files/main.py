exec(open('chain.py').read())
import glob
for f in sorted(glob.glob('s[0-9]*.py'),key=lambda f:int(f[1:-3])):
    if f!='s1.py': exec(open(f).read())
run()
