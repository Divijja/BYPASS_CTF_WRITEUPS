import sys, os, struct, time, select
sys.path.insert(0, "/tmp/ob")
from obasm import Program
from harness import Local

p = Program()
p.halt()
prog = p.buf
print("prog:", prog, "len", len(prog))

h = Local()
print("infd", h.infd, "outfd", h.outfd)
n1 = os.write(h.infd, struct.pack('<I', len(p.buf)))
print("wrote header bytes:", n1)
n2 = os.write(h.infd, p.buf)
print("wrote body bytes:", n2)
time.sleep(0.3)
out = h.drain(1.0)
err = h.stderr_drain(0.5)
print("stdout:", out)
print("stderr:", err)
h.close()
