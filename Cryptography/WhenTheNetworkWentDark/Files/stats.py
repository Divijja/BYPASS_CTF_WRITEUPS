import json, collections, sys
d = json.load(open(sys.argv[1]))
caps = d["captures"]
print(len(caps), [ (q, len(r)) for q, r in caps])
# row labels per prime
sets = [set(r[0] for r in rows) for q, rows in caps]
allt = set().union(*sets)
print("labels", len(allt), min(allt), max(allt))
print("missing per prime", [sorted(allt - s)[:6] for s in sets][:3])
# g stats
for q, rows in caps[:3]:
    gs = [r[1] for r in rows]
    print(q, "g min/max/mean", min(gs), max(gs), sum(gs)/len(gs))
    zeros = sum(1 for r in rows for x in r[2] if x == 0)
    print(" zero a entries", zeros, "expected", len(rows)*38/q)
    # duplicates
    print(" dup g", len(gs)-len(set(gs)))
# transmission
print(d["transmission"][0], len(d["transmission"][1])//2, "bytes ciphertext")
