from chain import *
B=rec(9);a2='JJTH9P38YXF6SBRJZFTPU57SH4U9BQVJ'
print(hashlib.sha256(a2.encode()).hexdigest()==B[1]['observations'][0]['json']['answer_sha256'])
save(9,[open('out/p9.txt').read(),a2]);show(rec(10),700)
