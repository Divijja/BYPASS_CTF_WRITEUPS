from lib import *
x=load(33)['data']
submit(33,[m for m in range(256) if all(((m>>a)^(m>>b))&1==v for a,b,v in x['constraints'])])
