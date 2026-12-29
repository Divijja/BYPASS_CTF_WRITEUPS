import sys
sys.path.insert(0, "/tmp/ob")
from obasm import Program
from harness import Local

p = Program()
p.halt()
h = Local()
h.send_program(p.buf)
import time
time.sleep(0.3)
out = h.drain(1.0)
err = h.stderr_drain(0.5)
print("stdout:", out)
print("stderr:", err)
print("prog bytes sent:", p.buf)
h.close()
