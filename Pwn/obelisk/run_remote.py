import sys
sys.path.insert(0, "/tmp/ob")
from remote_harness import Remote
from exploit import run_exploit
import time

HOST = "20.207.193.56"
PORT = 9104

h = Remote(HOST, PORT)
try:
    run_exploit(h)
    time.sleep(1.0)
    out = h.drain(5.0)
    print("[*] FINAL OUTPUT:", out)
    try:
        print("[*] as text:", out.decode(errors="replace"))
    except Exception:
        pass
finally:
    h.close()
