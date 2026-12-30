"""Run all three stages: python solve_all.py"""
import subprocess, sys, os
here = os.path.dirname(os.path.abspath(__file__))
p = lambda *a: os.path.join(here, *a)
os.makedirs(p('output'), exist_ok=True)
rec = p('output', 'recovered.png')
for cmd in (['stage1_survey.py', p('Jacksons_Lost_Patrol.png'), rec],
            ['stage2_atlas.py', rec, p('output')],
            ['stage3_archive.py', rec, p('output', 'dispatch.txt'), p('output')]):
    subprocess.run([sys.executable, p(cmd[0]), *cmd[1:]], check=True)
