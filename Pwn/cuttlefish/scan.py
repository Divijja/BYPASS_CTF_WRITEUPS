import subprocess, struct, time, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from build import *

DIR = os.path.dirname(os.path.abspath(__file__))

def run_scan(start_idx, count, step=1):
    # program: loadimm r0=start_idx; loadimm r2=step; loop{ indread(r1,r0); print(r1); add(r0,r2) }
    prog = loadimm_u(0, start_idx & 0xFFFFFFFFFFFFFFFF)
    prog += loadimm_u(2, step & 0xFFFFFFFFFFFFFFFF)
    per_iter = indread(1, 0) + printreg(1) + add(0, 2)
    max_body = 0x800 - len(prog)
    n = min(count, max_body // len(per_iter))
    for _ in range(n):
        prog += per_iter
    packet = make_packet(prog)

    p = subprocess.Popen(
        ["./ld-linux-x86-64.so.2", "--library-path", ".", "./cuttlefish"],
        cwd=DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    time.sleep(0.05)
    try:
        with open(f"/proc/{p.pid}/maps") as f:
            maps = f.read()
    except Exception as e:
        maps = f"<no maps: {e}>"
    out, err = p.communicate(packet, timeout=5)
    nl = out.find(b"\n")
    data = out[nl+1:] if nl != -1 else out
    vals = []
    for i in range(n):
        chunk = data[i*8:(i+1)*8]
        if len(chunk) < 8:
            break
        vals.append(struct.unpack("<Q", chunk)[0])
    return maps, vals, err, out

if __name__ == "__main__":
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    maps, vals, err, out = run_scan(start, count)
    print("=== RAW OUT (repr, first 80) ===")
    print(repr(out[:80]))
    print("=== MAPS ===")
    print(maps)
    print("=== STDERR ===")
    print(err.decode(errors="replace"))
    print("=== VALUES (index -> value) ===")
    for i, v in enumerate(vals):
        print(start + i, hex(v))
