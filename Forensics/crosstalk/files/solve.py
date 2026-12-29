import sys, struct, hashlib

pc = open(sys.argv[1], 'rb').read()
d = open(sys.argv[2], 'rb').read()
off, ids = 24, []
while off + 16 <= len(pc):
    n = struct.unpack('<I', pc[off+8:off+12])[0]
    p = pc[off+16:off+16+n]; off += 16 + n
    udp = p[14 + (p[14] & 15) * 4:]
    ids.append(udp[8:10])
key = bytes(i[1] for i in ids)
print('high:', bytes(i[0] for i in ids), 'key:', key.hex())
ks = b''.join(hashlib.sha256(key + b'CTR' + i.to_bytes(4, 'big')).digest() for i in range((len(d) + 31) // 32))
out = bytes(a ^ b for a, b in zip(d, ks))
print('blob sha256:', hashlib.sha256(d).hexdigest(), len(d))
print('flag offset:', out.find(b'BYPASS_CTF{'))
print(out)
