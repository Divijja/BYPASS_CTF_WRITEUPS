import json
exec(open('chain.py').read())
d=json.load(open('note1.json')) if os.path.exists('note1.json') else json.loads(dec(1,prev))
ev={e['name']:e['json'] for e in d['evidence']}
S=ev['catalog.json']['stars']; P=ev['plate.json']
D=[complex(*p) for p in P['detected_stars']]; F=[complex(*p) for p in P['fiducials']]
Z={i:complex(x,y) for i,x,y in S}; C=P['possible_fiducial_ids']
def fit(pairs,refl):
    z=[Z[i].conjugate() if refl else Z[i] for i,_ in pairs]; p=[q for _,q in pairs]
    mz=sum(z)/len(z); mp=sum(p)/len(p)
    a=sum((q-mp)*(u-mz).conjugate() for u,q in zip(z,p))/sum(abs(u-mz)**2 for u in z)
    return a,mp-a*mz
best=None
for refl in (0,1):
  for c1 in C:
    for c2 in C:
      if c1==c2: continue
      a,b=fit([(c1,F[0]),(c2,F[1])],refl)
      if not .79<=abs(a)<=2.42: continue
      img={c:a*(Z[c].conjugate() if refl else Z[c])+b for c in C}
      m=[c1,c2]
      for f in F[2:]:
          c=min(C,key=lambda c:abs(img[c]-f))
          if abs(img[c]-f)<30: m.append(c)
      if len(m)<5 or len(set(m))<5: continue
      pairs=list(zip(m,F))
      for it in range(8):
          a,b=fit(pairs,refl)
          T={i:a*(z.conjugate() if refl else z)+b for i,z in Z.items()}
          cand=sorted((abs(T[i]-q),i,k) for k,q in enumerate(D) for i in T if abs(T[i]-q)<=(4 if it>2 else 10))
          ui=set();uk=set();g=[]
          for dist,i,k in cand:
              if i not in ui and k not in uk and i not in m: ui.add(i);uk.add(k);g.append((i,k,dist))
          pairs=list(zip(m,F))+[(i,D[k]) for i,k,_ in g]
      if best is None or len(g)>best[0]: best=(len(g),m,g,abs(a),refl,max(abs(T[c]-f) for c,f in zip(m,F)))
print(best[0],best[1],best[3],best[4],best[5],max(x[2] for x in best[2]))
ans=','.join(sorted(x[0] for x in best[2]))+'|'+','.join(sorted(best[1]))
print(ans)
json.dump(ans,open('a1.json','w'))
unlock(2,ans)
