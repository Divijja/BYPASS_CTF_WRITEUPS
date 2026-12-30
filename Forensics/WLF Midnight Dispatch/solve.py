#!/usr/bin/env python3
"""Usage: python3 solve.py WLF_Midnight_Dispatch.pcap   (needs numpy)"""
import os,sys,subprocess
here=os.path.dirname(os.path.abspath(__file__));sc=os.path.join(here,'scripts')
pcap=os.path.abspath(sys.argv[1]);work=os.path.join(here,'work');os.makedirs(work,exist_ok=True)
env=dict(os.environ,PYTHONPATH=sc,PYTHONDONTWRITEBYTECODE='1')
for name in ['stage1_outer','stage2_inner']+[f'set{i:02d}' for i in range(1,18)]:
    print(f'=== {name}',flush=True)
    subprocess.run([sys.executable,os.path.join(sc,name+'.py')]+([pcap] if name=='stage1_outer' else []),cwd=work,env=env,check=True)
