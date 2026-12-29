import sys, time
sys.path.insert(0, "/tmp/ob")
from remote_harness import Remote
from exploit_diag import run_diag

HOST = "20.207.193.56"
PORT = 9104

h = Remote(HOST, PORT)
try:
    run_diag(h)
    time.sleep(1.0)
    out = h.drain(5.0)
    print("FINAL OUTPUT:", out)
finally:
    h.close()
