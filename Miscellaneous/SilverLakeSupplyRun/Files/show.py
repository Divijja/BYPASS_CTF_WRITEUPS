import json,sys
S={}
def solver(n): return lambda g:g
d=json.load(open(sys.argv[1]))
for c in d['cases']:
    s=json.dumps(c)
    print(len(s)); print(s[:int(sys.argv[2])]); print()
