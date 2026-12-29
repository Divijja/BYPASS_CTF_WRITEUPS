# Restores the original files: python -I unpack.py <new_folder>
import os,re,sys,shutil
here=os.path.dirname(os.path.abspath(__file__)); dst=sys.argv[1]; os.makedirs(dst)
for f in sorted(os.listdir(here)):
    p=os.path.join(here,f)
    if re.match(r'\d\d_.*\.txt$',f):
        d=open(p,'rb').read(); i=0
        while i<len(d):
            e=d.index(b'\n',i); m=re.match(rb'===== FILE: (.+) \((\d+) bytes\) =====$',d[i:e]); n=int(m[2])
            open(os.path.join(dst,os.path.basename(m[1].decode())),'wb').write(d[e+1:e+1+n]); i=e+1+n+1
    elif os.path.isdir(p): shutil.copytree(p,os.path.join(dst,f))
    elif f not in ('unpack.py','README.md'): shutil.copy(p,dst)
