import sys
sys.path.insert(0, "/tmp/ob")
from harness import Local
from exploit import run_exploit

h = Local()
try:
    run_exploit(h)
    import time
    time.sleep(0.5)
    out = h.drain(2.0)
    print("[*] FINAL OUTPUT:", out)
    err = h.stderr_drain(0.3)
    if err:
        print("[*] stderr:", err)
finally:
    h.close()
