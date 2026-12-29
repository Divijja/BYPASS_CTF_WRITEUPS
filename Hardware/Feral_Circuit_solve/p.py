import sys,collections,pickle
v={'A':0,'B':0,'C':0,'D':0,'E':0}
rows=[];prev='0'
with open(sys.argv[1]) as f:
    for line in f:
        if line.startswith('$enddefinitions'):break
    for line in f:
        line=line.strip()
        if not line or line[0] in '#$':continue
        if line[0]=='b':
            val,k=line[1:].split();v[k]=int(val,2)
        else:
            val,k=line[0],line[1:]
            if k=='A':
                if prev=='0' and val=='1':rows.append((v['B'],v['C'],v['D'],v['E']))
                prev=val
pickle.dump(rows,open(sys.argv[2],'wb'))
print(len(rows),collections.Counter(r[0] for r in rows))
