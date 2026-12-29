import struct, sys

data = open(sys.argv[1], 'rb').read()
off, n = 24, 0
while off + 16 <= len(data):
    ts, us, incl, orig = struct.unpack('<IIII', data[off:off+16])
    off += 16
    p = data[off:off+incl]
    off += incl
    n += 1
    ip = p[14:]
    ihl = (ip[0] & 15) * 4
    proto = ip[9]
    src = '.'.join(map(str, ip[12:16])); dst = '.'.join(map(str, ip[16:20]))
    ipid = struct.unpack('>H', ip[4:6])[0]
    l4 = ip[ihl:]
    head = f'{n:3} {ts}.{us:06} {src}>{dst} proto={proto} id={ipid:#x} ttl={ip[8]} len={incl}'
    if proto == 17:
        sp, dp = struct.unpack('>HH', l4[:4])
        pl = l4[8:]
        if 53 in (sp, dp):
            txid, flags, qd, an, ns, ar = struct.unpack('>6H', pl[:12])
            i, labels = 12, []
            while pl[i]:
                labels.append(pl[i+1:i+1+pl[i]]); i += 1 + pl[i]
            qtype = struct.unpack('>H', pl[i+1:i+3])[0]
            extra = pl[i+5:]
            print(head, f'{sp}>{dp} txid={txid:#06x} fl={flags:#x} t={qtype}', b'.'.join(labels), extra.hex())
        else:
            print(head, f'{sp}>{dp}', pl)
    else:
        print(head, l4.hex())
